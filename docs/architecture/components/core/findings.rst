``core/findings``
=================

.. comp:: ``core/findings``
   :id: COMP_CORE_FINDINGS
   :part_of: SUB_ENGINE

   **Owns:** The mechanical guidelines' evaluation (ADR-012 D4, A3 increments 3 and 4):
   ``Finding``, its record in D5's shape, ``fingerprint`` (twelve hex of
   SHA-256 over the rule id and a kind-specific key, shared with the ruleset's
   exceptions), the ``pattern``, ``boundary`` and ``cochange`` evaluators over
   the changed files, a ``fitness`` boundary answered from its test's latest
   run over the tree in hand (``fitness_answer``, ``FitnessAnswer``, the
   ``Fitness`` callable, ADR-032 increment 5), an ``each`` template's derived
   path (``derive``), with
   path and fingerprint exceptions named and unanswerable files counted as
   findings; the ratchet's arithmetic (``ratchet``, ``Stale``, ``counted``, A3
   increment 5) over the entries ``core/rules`` read; the only-shrinks
   arithmetic (``growth``, ``Growth``, A3 increment 6) between the base
   branch's entries and the change's, through the change's renames; a judgement
   rule's mechanical N/A conditions (``na_answer``, ``NaAnswer``, A4 increment
   2), ``no_added_match`` and ``no_executable_change`` over the rule's files,
   read through ``core/guidelines``' ``meets`` (A4's DN-3); for a rule derived
   from the layer map (ADR-032 D2), a reference crosses when its target lies
   in an outer layer (its ``paths`` minus its ``exclude``), and a file the map
   places in two layers is one unanswerable finding naming both, whose fix is
   an ``exclude``; a boundary list's ``except`` taken back out of it, and an
   external reference judged only by the check's ``packages``; for a rule
   derived from the plugins map (ADR-033, :need:`DEC_ADR_033_I2`), whether a
   target crosses is decided through the map by one function per derived
   rule, and a source file two plug-ins hold is one unanswerable finding
   naming both; the tree kinds ``exists`` and ``listed``
   (:need:`DEC_ADR_033_I3`), each asked once per rule when the change touches
   a file it covers, ``exists`` over the tree's file list and ``listed`` over
   its file's ids, every finding fingerprinted; a pattern's ``key_prefix``,
   a namespace key that does not start with its plug-in's id; the
   derived-only tree kind ``declared`` (:need:`DEC_ADR_033_I4`), one
   fingerprinted finding at its anchor where the map names no removal-test
   selector; the derived-only kinds of :need:`DEC_ADR_033_I5`: ``ranged``
   (a plug-in's sdk range missing or excluding the SDK version) and
   ``approved`` (an external plug-in's capabilities the user did not
   approve), each asked once at its anchor, and ``semver``, the SDK's
   compat test answered as a fitness test is and, on a red run, the base's
   version asked of the injected ``SdkBase`` (``BaseVersion``): clean when
   the major version rose; and ``touches``, a baseline entry's path (a file, or the folder an ``exists``
   finding sits at) touched by the change; the ``markers`` engine
   (ADR-041 D7, :need:`DEC_ADR_041_I6`, ``patterns.rst#domain.specification``):
   a changed file's markers, through the injected ``Markers`` callable,
   counted per kind and name in the tree and at the merge base through
   ``History``, each rise a finding on the line of a marker new by
   fingerprint (rule, kind, name and line), a file the injected
   ``SetAside`` callable names set aside and named, and either side
   unreadable an unanswerable finding. ``MarkerLike`` is the structural view
   of the adapter's ``Marker`` value object (``patterns.rst#domain.value-object``),
   ``Markers`` a port ``core/rules`` adapts the adapters to
   (``patterns.rst#gof.adapter``) and ``SetAside`` a predicate naming its
   reason (``patterns.rst#domain.specification``), both injected
   (``patterns.rst#enterprise.dependency-injection``). Since the engine
   seam (:need:`DEC_ADR_041_I6`), ``evaluate`` dispatches through tables
   beside ``_TREE_EVALUATORS``, keyed by the rule's strategy (its engine's
   name for ``pattern`` and ``boundary``, else its kind):
   ``_FILE_EVALUATORS`` per changed file (``regex``, ``markers``,
   ``imports``, ``cochange``) and ``_TEST_EVALUATORS`` once over the files
   a rule covers from a recorded run (``fitness``, ``semver``), each naming
   the inputs it needs; each entry a strategy (``patterns.rst#gof.strategy``)
   over one shared ``_Inputs``, so no engine's name is branched on

   The presence registry may be several files (:need:`DEC_ADR_045_I1`): a
   ``listed`` check holds its files as a tuple, an id none of them names is one
   finding at the first file, an id two of them name is found at the second, and
   a file that cannot be read is one finding, after which nothing is called
   missing

   Which files a standing pass has to name so that nothing of a rule's findings is left
   (``clearing_files``, :need:`DEC_ADR_044_I1`), decided by how the rule's strategy is asked.

   **Never does:** Read a file, list the tree, call ``git``, or ask an adapter
   directly: the bytes, the file list, the mask, the references and the
   change's history (``History``) arrive as callables. Give a cochange finding a fingerprint (DN-4). Decide a
   gate's verdict or level (``core/rules`` does). Persist a finding (DN-16)

``CFIND`` is ``core/findings``, the evaluators of the mechanical guidelines
(IDEA_031 A3 increments 3 and 4, ADR-012 D4, D5 and the A3 rulings DN-2 to
DN-4 and DN-13). It holds ``Finding``, the ``fingerprint`` every pattern and
boundary finding and every exception is named by (the first twelve hex digits
of SHA-256 over the rule id and a kind-specific key, never a line number), and
the ``pattern``, ``boundary`` and ``cochange`` evaluators. It is pure: the file
bytes, the adapters' lexical mask, their references, what git knows about
the change (``History``) and, for a ``fitness`` rule, the answer of its test's
recorded runs (``Fitness``) arrive as callables, and it makes no file read and
no ``git`` call. ``RULES --> CFIND`` is the one caller, ``guidelines.mechanical_clean``,
which does every read from the tree in hand, over the changed files alone
(``_changed_set``). ``CFIND --> CGUIDE`` is the ruleset model it evaluates, and
``CFIND --> MANIFEST`` is the one spelling of a declared path (``project_relative``).
Its globs are matched through ``core/guidelines``' ``matches``, over the one glob
matcher (``glob_matches``, lifted out of ``core/rules``' ``_first_matching_glob``),
so a guideline's globs match exactly as every other declared glob does. A pattern matches each line of the masked text, one
finding per matching line. A boundary checks each reference a changed file
under ``applies_to`` makes against its ``forbid`` or ``only`` list; a
``fitness`` boundary (ADR-032 D3, :need:`DEC_ADR_032_I5`) asks instead for the
latest recorded run of its ``test`` selector over the tree in hand
(``fitness_answer``, pure over the ``test_runs`` records and the tree's
signature that ``core/rules`` hands in): passed is clean for every file the
rule covers, failed is one finding naming the test, with no fingerprint, so
no baseline holds it, and no such run is unanswerable, its fix the
``invariant pipeline test --selector`` line that records one. Only
``guidelines.mechanical_clean`` hands the runs in; the edit-time advisory and
the baseline scans do not, and leave a fitness rule unevaluated. A cochange
``pair`` triggers on a changed file under ``applies_to`` (``any``, ``added`` on the
branch, or an ``executable`` change through the adapters' ``executable_text``,
optionally narrowed by an added line matching ``when.match`` through the mask
its ``in`` names), and is a finding when what ``then`` names did not change with
it: a file satisfies ``then`` only when it is in the changed set and git shows
it changed, so declaring a file is not changing it. A cochange ``registry``
finding is a changed file listed in an open entry of its registry, as the
change leaves the registry, at the outcome the entry's class maps to and with
that class's fix. A cochange finding describes the change and not the tree,
so it has no line and no fingerprint, and no baseline can hold it (DN-4). A
file no adapter can mask, answer references for or reduce to executable text,
and a fact git cannot give, is a failing finding, never a pass (a file of a
kind that cannot import has no references, which is an answer, BUG_188,
:need:`DEC_ADR_012_B188`); a file that
is not UTF-8 is not text, so no pattern or ``when.match`` applies, and the
verdict names it. The rule fails on a new or unanswerable finding of a
blocker guideline, or of a registry class mapped to blocker, and reports a
warn finding inside a pass. It warns in ``loose`` and ``standard`` and blocks in
``strict``, and ``core/machines`` injects it beside the other guidelines gates at
the landing. The findings are printed in D5's record shape on the verdict
(``invariant check guidelines.mechanical_clean --json``), and kept only in the
landing's guidelines record (A4 increment 6, below).

``CFIND`` also answers a judgement rule's mechanical N/A conditions (A4
increment 2, ADR-012 D5 item 5, DN-A12), through ``na_answer``, as a
``NaAnswer``: true, false naming each file and line that makes it so, or
unanswerable naming why. ``no_added_match`` asks whether a line the change
added to a rule file matches its regex, through the mask its ``in`` names;
``no_executable_change`` asks whether any rule file's ``executable_text``
differs from the merge base's. The rule's files are A4's DN-3 set (``meets``):
changed files present in the tree, under ``applies_to``, not path-excepted.
Both read the change through the same ``_ChangeFacts`` the cochange ``pair``
trigger reads it through, so "its executable code changed" and "an added
line matches" mean one thing in both. A fact git or an adapter cannot give is
unanswerable, never true; a file that is not UTF-8 has no added line to
match and is named. ``ruleset_valid`` refuses a ``no_added_match.in`` of ``code``,
``comments`` or ``strings`` unless a configured adapter offers ``mask``, as it
refuses a cochange ``when.in``.

The ratchet (A3 increment 5, ADR-012 D6) is ``CFIND``'s too, as arithmetic
only: ``ratchet`` takes the findings and the baseline entries ``core/rules``
read, and for each (rule, path, fingerprint) of a touched file, F findings
against N recorded give min(F, N) ``baselined``, never counted, F - N new, and
N - F stale. A baselined finding does not block whether or not its file is
touched (ruling 5); a cochange finding has no fingerprint, so it is never
baselined (DN-4). Stale entries are named in the verdict's detail and do not
fail it; failing them is ``guidelines.baseline_only_shrinks``' (DN-5, below).
The baseline's format is ``CGUIDE``'s
(``parse_baseline``, ``render_baseline``, ``baseline_rule_problems``): one entry
per line, ``rule-id  path  fingerprint  count``, read in full or not at all,
so a line that does not parse, a duplicate, a path outside the project, a
rule the ruleset lacks and a rule that is not pattern or boundary each fail
every gate that reads it rather than shrinking the record. ``core/rules``
reads it from the policy tree (``load_baseline``), as it reads the ruleset.
With ``guidelines.baseline`` null there is no baseline, and every pattern or
boundary finding is new (DN-1).

``guidelines.baseline_only_shrinks`` holds the baseline to D6's "only shrinks"
(A3 increment 6). It compares the baseline in the change with the base
branch's committed copy, read through git at the merge base, at the path the
base's own manifest names, so pointing the key at a new file is no amnesty.
The base's manifest is read where the project's level lives
(``Manifest.location``): in a store project the store's ``invariant.yaml``,
read with the guidelines records kept in the store at the commit where the
session's first docs-lock span began, or at the store's HEAD when it held
none, and missing there is a failure (ADR-014 D9, increment 4c-2,
:need:`DEC_ADR_014_I4C2`). Renames stay the repository's: an entry names a
code path.
``CFIND``'s ``growth`` is the arithmetic: both sides keyed by where a path ends
up after the change's renames (``renamed_files``, DN-7), and an added entry or
a raised count is growth. ``core/rules`` admits growth only as DN-6 allows: the
base configured no baseline, or the entry's rule is absent from the base's
ruleset or has a different ``applies_to``, ``check`` or ``exceptions`` there,
compared through ``CGUIDE``'s ``definition_of`` on the validated model, never as
text. The base ruleset is parsed as the merge base held it, its registries
read there through ``parse``'s ``read`` callable. A stale entry fails it too
(DN-5), by ``ratchet``'s arithmetic over the touched files, with ``invariant guidelines baseline --prune`` as the fix. A base copy that does not parse, or
that git cannot give, fails it rather than admitting everything. It blocks in
every profile, and ``core/machines`` injects it at the landing entry only when
a baseline is configured beside the ruleset (``BASELINE_GATES``).
