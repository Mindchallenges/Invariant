Dart, Flutter and Sphinx
========================

**Dart and Flutter (:need:`ADR-019 <DEC_ADR_019>`).**
``dart`` and ``flutter`` are detected from ``pubspec.yaml`` (``flutter`` when it
names an ``sdk: flutter`` dependency) and differ only in their runner:

.. code:: yaml

   project:
     ecosystems: [flutter]        # or [dart] for a pure Dart package
   # defaults, for dart (flutter: `flutter test`, `flutter test --coverage`):
   #   test:            dart test
   #   test_one:        dart test {selector}
   #   lint:            dart analyze
   #   coverage:        dart test --coverage-path={result_bundle}/lcov.info
   #   coverage_one:    dart test --coverage-path={result_bundle}/lcov.info {selector}
   #   coverage_report: cat {result_bundle}/lcov.info

The report is written inside the per-run result bundle, which is cleared
before each run, so a run that wrote none is refused rather than read as the
last one. ``parse_coverage`` reads lcov records (``SF:`` ... ``LF:`` ... ``LH:`` ...
``end_of_record``) and summary rows (``<path>.dart  <hit> <found>  <pct>%``) alike.
A project whose coverage command is its own script printing such rows sets
``commands.coverage_report: null``, because the script prints the measurement
itself; left at the default, the report leg reads an empty bundle and the run
is refused. Test counts come from the reporter's closing line per run
(``+P ~S -F: ...``), summed across runs, and ``No tests ran.`` is a hazard.
``carries_executable_code`` answers ``False`` only for a file marked
``// coverage:ignore-file`` and one holding only directives, typedefs, plain
enums and abstract signatures, the shapes the reporter writes no record for.
A package-relative ``SF:`` path suffix-matches a same-named file in another
workspace package, so a workspace reads coverage through rows that name
project paths. Both adapters offer the ``mask`` and ``imports`` guideline
engines for ``.dart`` (ADR-041 D8, :need:`DEC_ADR_041_I4`): a ``pattern`` rule
``in: code``, ``comments`` or ``strings`` reads a ``.dart`` file through one
reader of its comments and strings, and a ``.dart`` edit that changed only
comments or layout is set aside by ``coverage.meets_floor`` and by a cochange
``executable`` trigger. A file that reader cannot finish (an unclosed comment
or string, or interpolation nested past its bound) gets no mask and no
reduction. The docs assessment's source areas are the ``lib/src/``
subdirectories of the root package and of each member of a pub workspace.
A red run's failing tests are read from the reporter's closing ``Failing
tests:`` list, each ``<path>: <full name>`` named ``<project-relative
path>::<full name>``: ``flutter test`` prints the path absolute, and one outside
the project, or one naming no file there, leaves the whole run unnamed
(``suite:red``). Each is re-run alone through ``<path> --name '^<name>$'``, the
name escaped by Dart's regular-expression rules and the whole quoted for the
shell, never ``--plain-name``, which matches a substring; a ``test_one`` that
does not lead with ``dart test`` or ``flutter test`` (a script taking package
folders) gets no selector, and the red is kept. ``test_scope_of`` reads a
positional path, ``--name``/``-n``, ``--plain-name``/``-N``, ``--tags``/``-t`` and
``--exclude-tags``/``-x`` as narrowing, ``--reporter``/``-r``, ``--coverage``,
``--coverage-path``, ``--concurrency``/``-j`` and ``--no-pub`` as leaving the run
full, and anything else as doubt (ADR-041 D9, :need:`DEC_ADR_041_I5`).
``flutter`` reads two hazards from a run's resolved command (ADR-041 D6,
:need:`DEC_ADR_041_I6`): ``flutter_test.update_goldens``, a ``flutter test``
carrying ``--update-goldens``, which passes by rewriting what it compares
against; and ``flutter.no_explicit_device``, a ``flutter test`` of a path under
``integration_test/``, a ``flutter drive`` or a ``flutter run`` with no ``-d``
or ``--device-id``. ``flutter build`` names its target in its subcommand and is
never the second. A command led by neither ``flutter`` nor ``dart`` (a script,
a container or VM runner) is noted "cannot tell whether a device is named"
and raises nothing; a target holds its device through a declared ``device``
instead. Both adapters offer the ``markers`` engine (ADR-041 D7): ``//
ignore:`` and ``// ignore_for_file:`` names, ``coverage:ignore-line``,
``-start``, ``-end`` and ``-file``, and ``autoUpdateGoldenFiles = true`` in code,
each read through the same comments-and-strings reader, and an
``analysis_options.yaml``'s ``analyzer: errors: <name>: ignore``, ``linter:
rules: <name>: false`` and ``analyzer: exclude`` globs, read as YAML. A
``.dart`` file whose first non-blank line holds ``GENERATED CODE - DO NOT
MODIFY BY HAND`` is generated. A Dart or Flutter project's default guidelines
include the three marker rules (``dart.suppression_added``,
``dart.coverage_ignore_added``, ``flutter_test.update_goldens``), which
``invariant guidelines adopt`` adds to a project's ruleset.

**Sphinx (:need:`ADR-015 <DEC_ADR_015>` D1, built in :need:`ADR-018 <DEC_ADR_018>` increment 2).**
``sphinx``, also selected as ``docs``, is for a project whose own content is a
Sphinx project: a documentation repository, with no unit tests and no code to
measure.

.. code:: yaml

   project:
     ecosystems: [sphinx]
   vars:
     srcdir: source               # written by init: the directory holding conf.py
   # defaults:
   #   build:     sphinx-build -E -W --keep-going -n -b html {srcdir} {result_bundle}/html
   #   test:      sphinx-build -E -W --keep-going -n -b linkcheck -D linkcheck_retries=2 {srcdir} {result_bundle}/linkcheck
   #   test_one:  the test, then {selector}
   #   lint, coverage, coverage_one, coverage_report: none

- **Detection.** A ``conf.py`` at the root or under ``docs/``, ``doc/`` or ``source/``
  (each also one ``source/`` deeper). The docs project's source directory is
  skipped, as the engine resolved it (``docs.needs.srcdir``, or its default
  rule) and handed it to the adapter when it was made (``docs_srcdir``,
  ADR-020 D8, built in its increment 1); an adapter told nothing skips
  nothing, never a fixed ``docs/``. ``init`` tells it a new project's
  ``invariant-docs/``, and an existing project's own. So a Python project
  whose only Sphinx tree is its starter-shaped docs project at ``docs/`` is
  ``python``, not ``sphinx``, and a documentation repository keeping its
  content at ``docs/`` is detected as ``sphinx``, its docs project beside it
  in ``invariant-docs/`` (BUG_118's second cause). Two remaining trees are not
  guessed between: ``init`` writes no ``srcdir`` and its report names both.
  A ``pyproject.toml`` or ``setup.py`` beside a content tree does not make the
  repository ``python`` when every ``.py`` file it has (outside the docs
  project, dot directories and virtual environments) is the tree's own:
  ``conf.py``, an ``_ext/`` extension, or anything under a tree below the
  root. Python then yields and the project is ``sphinx`` alone; one more
  module anywhere keeps ``python`` first with ``sphinx`` stacked
  (:need:`DEC_ADR_015_B118`, BUG_118's first cause).
- **Commands.** ``-E`` re-reads every source, because an incremental build
  validates nothing it skips; ``-W`` turns a warning into a failure; ``-n`` is
  nitpicky; ``--keep-going`` reports every warning before failing. A failed
  link is retried once (``linkcheck_retries=2``). The output goes into the
  per-run result bundle under the state root, which the pipeline clears
  before each run, so a build never writes into the tree and two sessions
  never share an output directory. ``{srcdir}`` is a ``vars`` entry ``init`` fills
  in (``init_settings``). When the source directory's ``conf.py`` lists
  ``sphinx_needs`` in ``extensions``, ``init`` also writes ``commands.test`` and
  ``commands.test_one`` with the needs builder after linkcheck, joined with
  ``&&``, each carrying ``-E -W -n``, so sphinx-needs' own warnings fail the
  test. ``conf.py`` is read without running it: ``extensions`` from its literal
  assignments, ``+=``, ``append`` and ``extend``; where it is built at run time
  ``init`` says it could not read it and writes the linkcheck test alone. A
  secondary ``sphinx`` gets the same commands under ``commands.sphinx``.
- **Reading a run.** Every ``WARNING:``, ``ERROR:``, ``CRITICAL:`` and ``SEVERE:``
  line, and every linkcheck ``broken`` line, is a failure, named by document,
  line and warning type (``[ref.doc]``, ``[needs.link_outgoing]``; a docutils
  message carries its type on the line quoting the source). A run with any
  is not passed, whatever its exit status. The executed count is the
  documents each step read (``updating environment: N added, M changed``),
  summed over the steps. The record's note names the first eight failures and
  counts the rest, with the tree's paths spelled from the project.
- **Hazards.** ``sphinx.warnings_not_errors`` (a build without ``-W``: "build
  succeeded, N warnings") and ``sphinx.incremental`` (a build without ``-E``:
  "loading pickled environment") can overstate. ``sphinx.linkcheck_network``
  (a broken link whose reason is a connection, name-resolution or timeout
  error) can only understate. ``conf.py`` settings that narrow what passes
  (``linkcheck_ignore``, ``linkcheck_anchors = False``, ``nitpick_ignore``,
  ``nitpick_ignore_regex``, ``suppress_warnings``) are the project's stated
  choice: ``annotate`` notes each on the run with its pattern count, and none is
  a hazard, so none fails ``test.all_pass``.
- **Coverage is not applicable**, by name. ``coverage_applicable`` is false,
  with the reason "a documentation build executes no measurable lines". For a
  touched file the adapter claims (anything under a source directory, its
  documents, ``conf.py``, templates, static files and extensions; with
  ``conf.py`` at the root, only ``conf.py``, the documents and ``_static`` and
  ``_templates``), ``coverage.meets_floor`` answers *N/A: the sphinx adapter
  declares coverage not applicable, because a documentation build executes no
  measurable lines*, naming the files. Stacked with an ecosystem that has
  coverage (ADR-013), the other files are held to the floor as before, and the
  claimed ones are named in the verdict as set aside. ``doctor`` shows a
  ``coverage`` row, ``not applicable (sphinx)``.
- **Selectors.** ``owns_selector`` claims a document (``.rst``, or a MyST
  ``.md``). Several are appended together, which ``sphinx-build`` reads as the
  documents to write. ``test_scope_of`` is "full" with nothing after the
  command, "scoped" with filenames alone, and doubt for anything else.

**The lane (:need:`ADR-015 <DEC_ADR_015>` D2, built in its increment 2).** A
documentation repository runs ``methodology.pipeline: docs-project``, a shipped
lane: ``drafting``, ``reviewing`` and ``committed``, landing on ``test.all_pass``
(the test above) and ``privacy.clean``, with no red test, no coverage and no
build step (rulings 5 and 6; ``state_model.rst``). ``doctor``'s command rows
follow the lanes the project's sessions can run, ``commands.build`` and
``commands.lint`` are never required (a set one arms ``build.passes`` or
``lint.clean``, which ``docs-project`` does not carry, ADR-041 D1, D5), and an
unset ``commands.coverage`` passes where
every declared adapter declares coverage not applicable (``cli.rst``,
``doctor``).

**Accepted, not yet built (:need:`ADR-015 <DEC_ADR_015>` D3 to D5).** The
derivation of commands from CI (D3, D4). Adapters also gain
``related_selectors(changed)`` and ``global_inputs()`` for the measured cadence
(D5, increment 4). The docs project of ADR-018 is built by ``invariant docs build`` from its own environment, never through ``commands.*`` (ADR-018 D3,
D5; built in increment 3).
