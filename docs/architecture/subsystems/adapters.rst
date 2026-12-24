The ecosystem adapters
======================

.. sub:: The ecosystem adapters
   :id: SUB_ADAPTERS
   :part_of: SYS_INVARIANT
   :uses: SUB_ENGINE

   ``src/invariant/adapters/``: what is true of Python, Swift, Node, Dart or
   Sphinx: how to test, build, read coverage and tell a failure from a tool that
   broke. It decides nothing; a rule asks and judges.

The adapters, each arrow with what it carries:

.. mermaid::

   graph TD
       subgraph adapters["adapters/ — ecosystem knowledge"]
           GENERIC[generic]
           SWIFT[swift_xcode]
           PY[python]
           NODE[node]
           NODEPARTS["node_imports, node_coverage, node_findings, node_inert"]
           DART["dart / flutter (ADR-019)"]
           SPHINX["sphinx (ADR-015 D1)"]
           NODE -- "reads a tool's text through them" --> NODEPARTS
       end

An adapter supplies ecosystem knowledge the manifest should not have to spell
out: how to build, how to test a single unit, how to test SEVERAL, how to read
a coverage number, what that coverage run was even pointed at, how to tell a
real failure from a tooling failure. Adapters are selected in the manifest and
may be stacked; ``generic`` is the always-present fallback that executes literal
commands from the manifest and parses nothing.

Stacking means the same thing on both halves of the engine. Classification
asks every declared adapter, and the first with an opinion answers. A run
belongs to ONE ecosystem: a scoped run to the one whose adapter claims its
selectors (``owns_selector``), and a whole-suite run is one run for each. That
ecosystem's command runs it and that adapter reads it, and a gate asks the one
that owns the file it judges (``owns_path``, :need:`DEC_ADR_045_I3`). The flat ``commands.*``
are the primary's, and each further ecosystem has its own block (ADR-013).

Which adapters mask and read imports, and how:

+-----------------+-----------------------+-----------------------------+--------------------------+
| Adapter         | ``guideline_engines`` | Mask and                    | ``references``           |
|                 |                       | ``executable_text``         |                          |
+=================+=======================+=============================+==========================+
| ``python``      | ``mask``, ``imports`` | Through ``tokenize``, for   | Through ``ast``, for     |
|                 |                       | ``.py``. An f-string or     | ``.py``. Every import    |
|                 |                       | t-string is one string      | statement counts, at any |
|                 |                       | region, replacement fields  | depth. A relative import |
|                 |                       | included, on every          | resolves by the file's   |
|                 |                       | interpreter from 3.10, so a | package. An absolute one |
|                 |                       | verdict never depends on    | resolves against the     |
|                 |                       | which interpreter ran.      | first ancestor of the    |
|                 |                       |                             | file with no             |
|                 |                       |                             | ``__init__.py``, then    |
|                 |                       |                             | the project root, and is |
|                 |                       |                             | the project's when its   |
|                 |                       |                             | first segment is a       |
|                 |                       |                             | module, a package, or a  |
|                 |                       |                             | directory holding Python |
|                 |                       |                             | there.                   |
|                 |                       |                             | ``from pkg import name`` |
|                 |                       |                             | is the submodule's file  |
|                 |                       |                             | when ``name`` is one,    |
|                 |                       |                             | else the package's       |
|                 |                       |                             | ``__init__.py``. A       |
|                 |                       |                             | project import that does |
|                 |                       |                             | not resolve, and a       |
|                 |                       |                             | syntax error, make the   |
|                 |                       |                             | file unanswerable.       |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``swift_xcode`` | ``mask``              | One region reader           | ``None``. A Swift        |
|                 |                       | (``_swift_regions``) for    | module's layers are      |
|                 |                       | ``.swift``, consumed by the | folder-to-type           |
|                 |                       | comment-and-string blanker, | references, which need a |
|                 |                       | the coverage reducer and    | symbol index (ADR-012    |
|                 |                       | the mask. Known limits: a   | ruling 3).               |
|                 |                       | raw string's ``#"…"#``      |                          |
|                 |                       | delimiter and a quote       |                          |
|                 |                       | inside a ``\( )``           |                          |
|                 |                       | interpolation are read as   |                          |
|                 |                       | ordinary quotes.            |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``node``        | ``imports``           | ``None``. A node mask is    | Through                  |
|                 |                       | IDEA_038's other half.      | ``adapters/node_imports``|
|                 |                       |                             | for ``.ts``, ``.tsx``,   |
|                 |                       |                             | ``.js``, ``.jsx``: one   |
|                 |                       |                             | lexer (comments, quotes, |
|                 |                       |                             | templates, regular       |
|                 |                       |                             | expressions, JSX), then  |
|                 |                       |                             | every static ``import``, |
|                 |                       |                             | ``export ... from``,     |
|                 |                       |                             | ``require`` and          |
|                 |                       |                             | ``import()`` of a string |
|                 |                       |                             | literal. Relative        |
|                 |                       |                             | specifiers resolve from  |
|                 |                       |                             | the file, others through |
|                 |                       |                             | the nearest              |
|                 |                       |                             | ``tsconfig.json``'s      |
|                 |                       |                             | ``paths`` and            |
|                 |                       |                             | ``baseUrl``, with        |
|                 |                       |                             | TypeScript's extension   |
|                 |                       |                             | and ``index`` rules. A   |
|                 |                       |                             | bare specifier nothing   |
|                 |                       |                             | resolves is outside the  |
|                 |                       |                             | project; a relative one  |
|                 |                       |                             | or an alias that         |
|                 |                       |                             | resolves nowhere, and a  |
|                 |                       |                             | file the lexer cannot    |
|                 |                       |                             | finish, make the file    |
|                 |                       |                             | unanswerable             |
|                 |                       |                             | (:need:`DEC_ADR_032_I5`).|
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``generic``,    | none                  | ``None``. ``sphinx`` reads  | ``None``.                |
| ``sphinx``      |                       | ``conf.py`` only for its    |                          |
|                 |                       | own settings.               |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+
| ``dart``,       | ``mask``, ``imports``,| One region reader           | Through                  |
| ``flutter``     | ``markers``           | (``_dart_regions``) for     | ``adapters/dart_imports``|
|                 |                       | ``.dart``, consumed by the  | for ``.dart``: the       |
|                 |                       | mask, ``executable_text``   | ``import``, ``export``   |
|                 |                       | and the declaration reader  | and ``part`` directives  |
|                 |                       | behind                      | before the first         |
|                 |                       | ``carries_executable_code`` | declaration, every URI   |
|                 |                       | (ADR-019 D6). Comments      | of a conditional import  |
|                 |                       | nest; strings are single,   | included. ``package:``   |
|                 |                       | double or triple, raw or    | names a project package  |
|                 |                       | not. ``$name`` is part of   | by its ``pubspec.yaml``  |
|                 |                       | its string, and ``${ }`` is | name and resolves into   |
|                 |                       | code, read recursively to a | its ``lib/``; relative   |
|                 |                       | bounded depth. A file it    | URIs from the file.      |
|                 |                       | cannot finish answers       | ``dart:`` and other      |
|                 |                       | ``None``                    | packages are outside the |
|                 |                       | (:need:`DEC_ADR_041_I4`).   | project; a project       |
|                 |                       | ``markers`` reads the       | target that is no file   |
|                 |                       | masks, and an               | makes the file           |
|                 |                       | ``analysis_options.yaml``   | unanswerable             |
|                 |                       | as YAML                     | (:need:`DEC_ADR_032_I5`).|
|                 |                       | (:need:`DEC_ADR_041_I6`).   |                          |
+-----------------+-----------------------+-----------------------------+--------------------------+

Both questions take text, and text is what decodes as UTF-8. A file that does
not decode is not text: the caller asks no adapter about it, so it gets no
mask and no reduction, and nothing is relaxed. The comment-only exclusion
already reads the working copy that way; the pattern evaluator
(``core/findings``) reads every file it masks that way, and names each file it
set aside as not text.

The ``swift_xcode`` adapter exists first because the originating project needs
it, and because it carries the most instructive ecosystem traps — a build tool
whose exit codes can silently drop whole test suites, and a destination
argument whose convenient form resolves to the wrong thing.

The ``dart`` and ``flutter`` adapters (ADR-019) are one class family:
``FlutterAdapter`` subclasses ``DartAdapter`` and changes only its default
commands (``flutter test`` for ``dart test``) and its detection (a ``pubspec.yaml``
with an ``sdk: flutter`` dependency, else ``dart``). Their coverage run writes
lcov into the per-run result-bundle directory, which the pipeline clears
before each run, so a run that wrote no report cannot be read as the last
one; ``parse_coverage`` reads lcov records and ``<path> <cells> <pct>%`` summary
rows alike, anchored on ``.dart``, keeping a file's lower figure when it is
read twice. ``read_run`` reads only the console, because the bundle holds the
report and no test counts.

The ``sphinx`` adapter (ADR-015 D1, built in ADR-018 increment 2; manifest.md,
"Adapters") is the first whose coverage is not applicable, and it brought
three questions to the base: ``coverage_applicable`` with ``coverage_reason``
and ``claims(relative, root)``, which ``core/rules``' ``coverage.meets_floor``
asks to answer N/A by name for the files an adapter without coverage claims
(``_coverage_not_applicable``), before it asks for any measurement;
``annotate(result, root)``, asked by ``domains/pipeline`` and ``domains/sweep``
after ``read_run``, because a run's adapter cannot otherwise see the project's
files, and what it adds is a note, never a hazard; and ``init_settings(root)``,
which ``init`` asks for the settings a static default cannot know, placing a
secondary ecosystem's commands under its own key. Its detection skips the
docs project's source directory (ADR-018 D3), so a project whose only Sphinx
tree is its docs project is not a ``sphinx`` ecosystem. It reads ``conf.py``
through ``ast``, never by running it. It offers no guideline engine, so in the
table above it is with ``node`` and ``generic``.

Detection is one question per adapter, and one more the registry asks of
them together (:need:`DEC_ADR_015_B118`, BUG_118). An ecosystem whose marker
is only a packaging file, Python's ``pyproject.toml`` or ``setup.py``, sets
``yields_to_held_content``; the base's ``yields_to(root, others)`` then walks
the project for its source files (``source_suffixes``, never inside the docs
project, a dot directory, ``__pycache__``, ``node_modules`` or a virtual
environment) and yields when there is at least one and another detected
adapter ``holds`` every one. ``detect()`` drops each adapter that yields. The
sphinx adapter ``holds`` its content trees, ``conf.py`` and ``_ext/``
included, so a documentation repository whose only Python is its Sphinx
tree is ``sphinx`` alone, and a Python package beside a root ``conf.py``
stays ``python`` with ``sphinx`` stacked. The arrows are unchanged: the
registry already holds every adapter, and no adapter names another.
