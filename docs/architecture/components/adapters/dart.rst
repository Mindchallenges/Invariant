``adapters/dart``
=================

.. comp:: ``adapters/dart``
   :id: COMP_ADAPTERS_DART
   :part_of: SUB_ADAPTERS

   **Owns:** the ``dart`` and ``flutter`` ecosystems (ADR-019): detection from
   ``pubspec.yaml``, the two runners' default commands, the ``package:test``
   reporter's counts and lcov coverage, and the ``imports`` engine for
   ``.dart`` (ADR-032 increment 5, :need:`DEC_ADR_032_I5`):
   ``adapters/dart_imports`` reads the ``import``, ``export`` and ``part``
   directives and resolves ``package:`` URIs through the project's own
   ``pubspec.yaml`` names into their ``lib/``, and relative URIs from the
   file; any other ``package:`` name is an external reference to that
   package (:need:`DEC_ADR_033_I2`); the package files that cannot import
   (``importless_files``: ARB, ``pubspec.yaml``, ``l10n.yaml`` and pub's
   documents, :need:`DEC_ADR_012_B188`); and the findings ``dart analyze`` and
   ``flutter analyze`` print, either format read by both adapters
   (``lint_findings``: ``adapters/dart_lint`` reads every line the analyzer
   prints on the standard output, :need:`DEC_ADR_041_I2`); the one reader of
   Dart's comments and strings (``_dart_regions``: nested comments, raw and
   triple strings, ``${ }`` interpolation read as code to a bounded depth),
   which the ``mask`` engine, ``executable_text`` and the declaration reader
   behind ``carries_executable_code`` all consume, so they cannot disagree;
   and its source areas, the ``lib/src/`` subdirectories of the root package
   and of each pub-workspace member (ADR-041 D8, :need:`DEC_ADR_041_I4`); a
   red run's failing tests, read from the reporter's ``Failing tests:`` list
   as ``<project-relative path>::<full name>``, each re-run alone through an
   anchored, escaped ``--name`` selector built only for a ``test_one`` led by
   ``dart test`` or ``flutter test``, and a ``dart test`` run's scope read from
   its narrowing and non-narrowing arguments (ADR-041 D9,
   :need:`DEC_ADR_041_I5`); the ``markers`` engine for ``.dart`` and
   ``analysis_options.yaml`` (``adapters/dart_markers``, ADR-041 D7,
   :need:`DEC_ADR_041_I6`): ``// ignore:`` and ``// ignore_for_file:`` names,
   ``coverage:ignore-*`` comments and ``autoUpdateGoldenFiles = true`` read
   through the region reader's masks, an options file's silenced lints and
   analyzer excludes read as YAML, and a build_runner header naming a
   generated file; and, for ``flutter`` only, the hazards read from a
   resolved command (ADR-041 D6, :need:`DEC_ADR_041_I6`):
   ``flutter_test.update_goldens``, a regex over the command, and
   ``flutter.no_explicit_device`` from its shell words (``command_hazards``),
   a command led by neither ``flutter`` nor ``dart`` noted "cannot tell
   whether a device is named".

   **Never does:** answer a mask, an executable text or a reduction for a file
   that is not ``.dart`` or that its reader cannot finish (``None``, which
   relaxes nothing); read ``.dart_tool/package_config.json`` or the pub cache:
   a package the project does not hold is outside it; select a test by
   ``--plain-name``, which matches a substring.
