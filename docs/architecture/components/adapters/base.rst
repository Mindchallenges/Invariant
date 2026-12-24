``adapters/base``
=================

.. comp:: ``adapters/base``
   :id: COMP_ADAPTERS_BASE
   :part_of: SUB_ADAPTERS

   **Owns:** the adapter interface every ecosystem implements (detection,
   default commands, ``read_run``, ``parse_coverage``, ``hazards``,
   ``source_areas``, ``mask``, ``references``, ``can_import``, ``claims``,
   ``annotate``,
   ``init_settings``; ``holds`` and ``yields_to``, how an ecosystem detected
   only by a packaging file gives way to another ecosystem's content tree that
   holds all its source, asked by the registry's ``detect``,
   :need:`DEC_ADR_015_B118`; ``source_suffixes``, the one list a source file is told
   by, which ``source_files`` filters on and ``source_globs`` spells as the
   globs the starter's default rules apply to, ADR-032 D4; ``test_globs``,
   its sibling, the globs relative to a plug-in's root its ``is_test_file``
   convention names, which fill the plugins block's kit ``tests`` part,
   ADR-033 D6, :need:`DEC_ADR_033_I1`; ``Reference`` and its external form,
   ``Reference.external``, a package the file imports from outside the
   project, ADR-033 D20, :need:`DEC_ADR_033_I2`; whether a kind of file can
   import at all (``can_import``), read from two lists of file-name globs an
   adapter extends as data, ``importless_files``, which starts from the kinds
   no ecosystem's code imports through (``IMPORTLESS_FILES``), and
   ``importing_files``, BUG_188, :need:`DEC_ADR_012_B188`; ``lint_findings``, the
   findings a lint run printed, each a ``LintFinding`` value object ``{path,
   line, code, message}``, ``None`` where the adapter cannot read them, and
   ``placed_findings``, the one placing of a printed path against the
   project, ADR-041 D5, :need:`DEC_ADR_041_I2`, through ``placed_path``, the
   one placing of a printed path, which Dart's failing tests share;
   ``selector_for``, the ``{selector}`` that re-runs one failing-test identity
   through a ``commands.test_one`` template, the identity quoted as one shell
   word unless an adapter knows its runner better, ADR-041 D9,
   :need:`DEC_ADR_041_I5`; ``Hazard.command``, a regex over the resolved
   command beside ``detect`` over the output, and ``command_reading``, the
   one reading of a run's resolved command every run site asks: the hazards
   whose ``command`` matches and ``command_hazards``, a ``CommandReading``
   value object of live hazards and notes, the base claiming nothing,
   ADR-041 D6, :need:`DEC_ADR_041_I6`; ``markers``, the suppressions,
   coverage ignores and golden rewrites a file holds, each a ``Marker``
   value object ``{kind, name, line}``, ``None`` where the adapter cannot read
   them, and ``is_generated``, a file its ecosystem's generator wrote, ADR-041
   D7, :need:`DEC_ADR_041_I6`; ``uses_every_core``, whether this ecosystem's
   test, coverage and build runs load the whole machine and so wait their
   turn, true unless an adapter says otherwise, as documents do,
   :need:`DEC_ADR_046_I5`), and ``generic``,
   the always-present fallback that
   executes the manifest's literal commands and parses nothing.

   ``owns_path``: whether a file is this ecosystem's, by its suffix, as a test
   file, or as one of ``setup_files``, the files that set its tools up; asked where
   a project declares several ecosystems (:need:`DEC_ADR_045_I3`)

   **Never does:** gate a transition; a hazard annotates a result, and a rule
   decides.

``core/ → adapters/`` is downward and therefore allowed, and it is how a rule
asks a question only an ecosystem can answer. ``coverage.meets_floor`` is the
case that shows the shape: an absent coverage row means either "never
measured" — the thing the gate exists to catch — or "nothing to measure",
which a bare protocol or an enum of cases can never escape. Only something
that knows the language can tell those apart, so the rule asks
``Adapter.carries_executable_code``, and an adapter with no opinion answers
``None``, which relaxes nothing. The rule keeps the policy; the adapter supplies
the fact. (``MANIFEST → adapters``, for command and rule-level defaults, is the
same arrow and predates it.)

What the adapter owes is a fact about the ECOSYSTEM: its language, and which
of its file kinds a compiler ever sees. The Swift one has been wrong about the
first half twice, in the same direction both times: it read a declaration as a
statement. A stored-property-only type was the first case
(BUG_025); a type-level constant — ``static let name = Notification.Name("…")``
in an extension — was the second, and the file that exposed it is seven bare
protocols and four such constants, absent from all ten targets of the consuming
project's coverage report. The discriminator is not "is there an initialiser"
but WHERE the binding lives: a ``static`` or global binding is emitted as a
lazily initialised global and earns no row, while an INSTANCE stored property's
initialiser is emitted into every ``init`` the type has and does. Anything the
reader cannot resolve to a literal — a call to a lowercase member, a value read
from another symbol, arithmetic, a closure — goes on meaning "carries code",
because this answer's asymmetry runs the same way as the rule's: a spurious
block is visible, and a file wrongly called inert passes unmeasured code in
silence.

The second half is coarser and was simply missing. That reader answers about a
Swift file's CONTENTS, so every other path answered "cannot tell" — correctly
refusing to relax, and leaving a consuming project blocked over ``Info.plist``,
a kind ``xccov`` cannot report on however it is written, in a change where the
property list was the load-bearing edit and the production Swift count was
zero (BUG_039). Both of the gate's own suggestions were dead ends: no test
clears it, and dropping the file from the declared set hides the change in
order to describe it. So the adapter now answers the kind question too, as an
**allowlist** of resource types — property lists and entitlements, strings and
string catalogs, storyboards and nibs, asset catalogs, build configuration
files — plus the directory bundles whose every payload is a resource, which is
the half that matters in practice: a touched path more often names a file
several components inside a catalog than the catalog itself.

A third table answers by exact file NAME, because some kinds carry their fact
in no suffix at all. ``Podfile`` has none and ``Podfile.lock``'s ``.lock`` says
nothing on its own, so a change touching CocoaPods' manifest was blocked with
both listed as unmeasured source (BUG_085). The table holds the dependency
manifests and lockfiles this ecosystem's resolvers read before a build —
CocoaPods and the Bundler that pins it, Carthage, SwiftPM's ``Package.resolved``
— and none of them is an input to any target. It names files and never
directories: what the manifests RESOLVE, under ``Pods/`` or
``Carthage/Checkouts/``, is vendored source ``xccov`` measures (BUG_041) and keeps
answering by its own kind. ``Package.swift`` is a manifest too, but it is Swift,
so it keeps the content reader's answer.

Four properties keep it as narrow as the reader beside it. Compiled kinds are
listed explicitly and tested first, so neither a later allowlist entry nor the
directory rule can reach a kind that list names. That guarantee is exactly as
wide as the list and no wider, which is worth stating plainly because it was
once written as though it were absolute: the C++ spellings ``.hxx``, ``.ipp``,
``.inl``, ``.cp`` and ``.c++`` were missing, and a compiled kind the table does not
name falls straight through to the directory rule (BUG_042). They are listed
now. The property is maintained by keeping the table complete, not by the
ordering alone.
An extension or file name absent from the allowlist answers ``None``, because inverting this
into "any extension I do not recognise is inert" is precisely the silent pass
the base ``None`` exists to prevent. Documentation and configuration
suffixes are deliberately absent from it: ``core/rules`` already holds ``.md``,
``.rst``, ``.json``, ``.yaml`` and ``.toml`` out of the changed-source set for every
ecosystem, and the same judgement written down in two layers is the
duplication that drifts.

And the fourth, which is about the QUESTION rather than the tables. The
directory rule is a statement about the project's own layout, so it is asked on
the **project-relative** spelling and abstains without one. Asked on an absolute
path it scans components above the repository root — a checkout that happens to
sit inside a directory named ``*.docc`` or ``*.xcodeproj`` would then relax the
coverage floor for every unlisted compiled file underneath it. Its neighbour
``is_test_file`` had been safe from this since BUG_019, but only because of a
comment at a call site in ``core/rules``; the guarantee lived where the
implementer could not see it, and the next ancestor-scanning rule written
walked into it. ``Adapter.carries_executable_code`` now takes both spellings and
says which answers which — the resolvable path for the reader that OPENS the
file, the project-relative one for anything reading a directory convention.

An absent row has a *third* cause, and it is about the project rather than the
file: the reporter was configured never to look there. A Python project setting
``[tool.coverage.run] source`` to its package directory can never produce a row
for a test file, so a session touching its own tests was handed a demand no
work could satisfy (BUG_019). That is the same seam and the same shape —
``Adapter.measured_scope`` supplies the reporter's configured directories, ``None``
means "cannot tell" and relaxes nothing, and ``coverage.meets_floor`` keeps the
policy of what to do about it.

The two questions must stay separate. A test file *does* carry executable code,
so answering ``carries_executable_code`` with ``False`` to relax the gate would be
a lie told to a rule — the exact failure the base ``None`` exists to prevent.
What is true of a test file is that nothing was ever pointed at it, which is a
different fact and now has its own question.

Note that ``measured_scope``'s asymmetry runs the *opposite* way to
``carries_executable_code``'s, because its answer is used to shrink what the gate
demands rather than to explain one file. Overstating the scope costs a spurious
block, which is visible; understating it excuses a file the reporter really
does measure. So an adapter that cannot resolve every configured entry must
answer ``None`` rather than the part of the scope it worked out.

A *fourth* question is about neither the file nor the project but the CHANGE:
a diff that rewrote only comments altered no line a coverage run could measure,
so the floor is asking it for work that cannot move the number being demanded
(BUG_026). ``Adapter.executable_text`` reduces a revision to what a coverage tool
would count, the rule compares the base and working revisions through it, and
``None`` relaxes nothing as before. It carries ``measured_scope``'s asymmetry, for
the same reason — reducing too little costs a spurious block, reducing too much
calls a real code change cosmetic. The Swift implementation is where that has
teeth: it must copy string literals VERBATIM, because the reader that answers
``carries_executable_code`` blanks their contents and would make ``"a"`` and ``"b"``
compare equal. The question takes the file's project-relative path, and an
adapter answers only for its own ecosystem's files. Without the path, the Swift
reducer answered first for every file in a project declaring ``swift_xcode``
before another ecosystem, read the single-quoted ``'http://a'`` in a Python or
TypeScript line as a quote and a comment, and excused a real change (BUG_103).
The Python implementation goes through ``tokenize``: comments, blank lines and
layout go, docstrings stay, so a comment-only Python edit is excused too and a
docstring edit is not (IDEA_031 A3.1).

``source_areas(root, tracked)`` (ADR-016 D2) names a project's source areas,
the directories an architecture doc should name, for the docs assessment.
The base answer is the directories one level below each ``measured_scope``
root holding a file ``source_files`` accepts; with no scope, the top-level
directories holding such a file among ``tracked``, the tracked files the
caller hands in. Python overrides it with the subpackages of each top
package (the measured roots that are packages, else the packages under
``src/`` and the root), falling back to the base. Dart and Flutter override it
with the layout pub gives a package (ADR-041 D8, :need:`DEC_ADR_041_I4`): the
subdirectories of ``lib/src/`` of the root package and of each member its
``pubspec.yaml``'s ``workspace:`` list names, or a package's ``lib`` where its
``lib/src`` holds none, so a ``test`` or ``tool`` folder is never an area. A
directory whose name starts with a dot is never an area, and ``None`` means
"cannot tell", which the assessment reports as a gap; a ``pubspec.yaml`` that
cannot be read answers it.

"How to read a coverage number" is the layer's quietest duty and the one whose
failures travel furthest, because everything downstream of it behaves correctly
on whatever picture it supplies. The Xcode adapter's row parser matched a
literal ``.swift``, so an Objective-C file ``xccov`` had genuinely measured arrived
at ``coverage.meets_floor`` looking exactly like a file no run had touched — the
rule then correctly refused to relax over a compiled kind, and the gate blocked
with no test anyone could write to clear it (BUG_041). The extensions it
accepts are now read from the same ``_COMPILED_SUFFIXES`` table the kind question
uses, so the two cannot drift; note that the asymmetry inverts between them. For
the kind question, a suffix wrongly listed would RELAX a gate, so the table is
conservative. For the row pattern, a suffix wrongly listed matches nothing while
one omitted drops a real measurement — so the parser takes the whole table.

``test_scope_of`` is the newest of those questions: given the tokens that follow
the project's own test or coverage template in a shell call, is that the whole
suite? It is asked by ``sweep.no_full_run``, and only ``"full"`` fires the rule, so
an adapter claims it only on positive evidence and answers ``None`` for anything
it cannot read (ADR-010 D5).

``selector_for`` is its sibling for one failing test: given an identity
``failing_test_ids`` read and the project's ``commands.test_one`` template, what
fills ``{selector}`` so the template runs that test and no other? The base
quotes the identity as one shell word. An adapter whose runner selects a test
by a pattern builds the pattern exactly, and answers ``None`` for a template it
cannot see the runner of, since a selector shaped for one tool and handed to a
script selects nothing (ADR-041 D9).

``join_selectors`` carries the layer's
usual asymmetry. Whether several test selectors are a space-separated list of
positional arguments or a repeated FLAG is a fact about the tool the manifest's
``commands.test_one`` template invokes, and the template is a project's to
rewrite — so an adapter with no confident answer returns ``None``, the domain
refuses the request, and the caller runs them one at a time. Guessing would
build a well-formed command against the wrong scope, which is the exact defect
the question exists to close: a repeated ``--selector`` used to keep only the
last, and report a healthy green for a scope nobody asked for (BUG_031).

``lexical_mask`` answers the guidelines domain's question about a file's text
(ADR-012 D4): the same text, the same lines and columns, with every region
outside ``code``, ``comments`` or ``strings`` blanked, so a ``pattern`` rule reads only
the region it names and reports a match where it sits. It is answered per
file, by the adapter whose ecosystem the file belongs to. Every other adapter
answers ``None``, and so does the owner for a file it cannot read to the end.
Stacking is the classification rule: the first adapter with an answer wins. A
file nobody can mask has no mask. It is never matched as raw text, because
that would widen what the rule reads without anyone seeing it.
``references(path, relative, root)`` answers the ``imports`` engine's question:
which project files does this file import? The answer is one ``Reference`` per
import, holding the target as a project-relative file, the line number and the
line's text, which a finding's fingerprint is taken from (ADR-012 D6). An
import of a standard-library or platform module is not reported. An import of
a third-party package is reported in ``Reference``'s external form, its
``package`` named and its ``target`` empty (ADR-033 D20,
:need:`DEC_ADR_033_I2`); it is outside the ``boundary`` kind except for a
derived plug-in rule whose check names that package. ``None`` means the
adapter cannot answer for the file. The base answers ``None``, and stacking is
the same rule again: the first adapter with an answer wins
(``core/rules._references``, which ``guidelines.mechanical_clean`` and the
baseline's writer hand to ``core/findings``).

``can_import(relative)`` is what the stack asks when no adapter answered
(BUG_188, :need:`DEC_ADR_012_B188`): can a file of this kind bring in another
file's code? ``True`` for a source file of the adapter's (``source_suffixes``)
and for a kind it names in ``importing_files``; ``False`` for a kind named in
``importless_files``, which cannot; ``None`` for a kind it does not know. One
``True`` settles it: the file could carry a reference nobody read, so it is
unanswerable and a boundary rule fails rather than passes. A source file its
own adapter cannot read or resolve is therefore never excused. With no
``True``, one ``False`` means the file has no references, an empty answer, and
a boundary rule passes it. A kind nobody knows stays unanswerable.

The kinds are file-name globs, matched whatever their case, and each is named:

+-------------------+--------------------------------+---------------------------------+
| Adapter           | ``importless_files``           | ``importing_files``             |
+===================+================================+=================================+
| every adapter     | JSON (``*.json``), raster      | none                            |
| (the base)        | images, audio, video and fonts |                                 |
|                   | (``IMPORTLESS_FILES``)         |                                 |
+-------------------+--------------------------------+---------------------------------+
| ``dart``,         | the base's, and ``*.arb``,     | none                            |
| ``flutter``       | ``pubspec.yaml``,              |                                 |
|                   | ``l10n.yaml``, ``README.md``,  |                                 |
|                   | ``CHANGELOG.md``, ``LICENSE``  |                                 |
+-------------------+--------------------------------+---------------------------------+
| ``node``          | the base's                     | the JSON its tools load code    |
|                   |                                | through: ``package.json``,      |
|                   |                                | ``tsconfig*.json``,             |
|                   |                                | ``jsconfig*.json``,             |
|                   |                                | ``*.config.json``,              |
|                   |                                | ``.*rc.json``                   |
+-------------------+--------------------------------+---------------------------------+

YAML, SVG, CSS, HTML, Markdown and shell are on no list as kinds, because each
can bring in another file; :need:`DEC_ADR_012_B188` gives the reason for each.

``guideline_engines`` is what an adapter offers the guidelines domain, a subset
of ``mask``, ``imports`` and ``markers``. ``guidelines.ruleset_valid`` refuses a pattern rule
reading anything but ``any`` unless a configured adapter offers ``mask``, an
``imports`` ``boundary`` rule unless one offers ``imports`` (DN-A14), and a
``pattern`` rule on the ``markers`` engine unless one offers ``markers``
(ADR-041 D7, :need:`DEC_ADR_041_I6`), so a ruleset
cannot ask for a reading the project's adapters cannot give. The refusal names
the alternatives: judgement, or the ``fitness`` boundary engine (ADR-032 D3,
:need:`DEC_ADR_032_I5`), which no adapter answers: it reads the pipeline's
recorded test runs, so any ecosystem, Swift included, can name its own
layering test as a rule's evidence.
