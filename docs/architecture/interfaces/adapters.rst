What an adapter answers
=======================

An adapter is a Python class exposing ecosystem knowledge:

.. code:: python

   class Adapter:
       id: str
       def detect(self, root: Path) -> bool: ...
       def default_commands(self) -> dict[str, str | None]: ...
       def parse_test_output(self, stdout: str, stderr: str, code: int) -> TestResult: ...
       def parse_coverage(self, raw: str) -> dict[str, float]: ...
       def source_files(self, changed: list[Path]) -> list[Path]: ...
       def carries_executable_code(self, path: Path) -> bool | None: ...
       def expected_failures_are_strict(self, root: Path, selectors) -> bool | None: ...
       def test_scope_of(self, extra_tokens) -> str | None: ...
       def owns_selector(self, selector: str) -> bool: ...
       def failing_test_ids(self, stdout: str, stderr: str, bundle, *, root) -> list[str] | None: ...
       def selector_for(self, test_id: str, template: str | None) -> str | None: ...   # ADR-041 D9
       def hazards(self) -> list[Hazard]: ...
       def command_hazards(self, command: str, *, device_named: bool = False) -> CommandReading: ...  # ADR-041 D6
       def command_reading(self, command: str, *, device_named: bool = False) -> CommandReading: ...  # asked by every run
       def references(self, path: Path, relative: Path, root: Path) -> list[Reference] | None: ...  # ADR-012 D4
       def owns_path(self, path: Path) -> bool: ...                # ADR-045 I3
       setup_files: tuple[str, ...]
       def can_import(self, relative: Path) -> bool | None: ...  # DEC_ADR_012_B188
       def markers(self, relative: Path, text: str) -> list[Marker] | None: ...  # ADR-041 D7
       def is_generated(self, relative: Path, text: str) -> bool: ...
       coverage_applicable: bool                                   # ADR-015 D1
       coverage_reason: str
       def claims(self, relative: Path, root: Path) -> bool: ...
       def annotate(self, result: TestResult, root: Path) -> TestResult: ...
       def init_settings(self, root: Path) -> tuple[dict, list[str]]: ...
       yields_to_held_content: bool                                # BUG_118
       def holds(self, relative: Path, root: Path) -> bool: ...
       def yields_to(self, root: Path, others) -> bool: ...
       uses_every_core: bool                                       # ADR-046 D18

``coverage_applicable``, ``claims``, ``annotate`` and ``init_settings`` are ADR-015
D1's, built with the ``sphinx`` adapter (below). Every other adapter keeps the
base answers: coverage applies, nothing is claimed, a run is not annotated and
``init`` writes nothing for it.

``uses_every_core`` says whether this ecosystem's test, coverage and build runs load the whole
machine. They then wait for the turn all heavy runs share, and typing them is refused
(:doc:`/architecture/functions/heavy-runs`). It is true unless an adapter says otherwise; ``sphinx``
does, since a documents build uses one core for about a minute.

``test_scope_of`` is asked by ``sweep.no_full_run`` at the hook, about a shell
call led by the project's own ``commands.test`` or ``commands.coverage`` template:
are the tokens after it the whole suite (``"full"``), a subset (``"scoped"``), or
"cannot tell" (``None``)? Only ``"full"`` fires the rule, so it is claimed only on
positive evidence — the base answer is "full" for nothing extra and doubt for
anything else. Python reads pytest's narrowing arguments (a positional, ``-k``,
``-m``, ``--lf``, ``--ff``, ``--deselect``) and its known non-narrowing options;
Swift reads ``-only-testing:`` and doubts ``-skip-testing:``; node claims nothing
past the bare script but ``--coverage`` alone, which measures a run and leaves
none of it out (ADR-010 D5).

``owns_selector`` is asked only where several ecosystems are declared, to
route a scoped run (see "Several ecosystems"). It claims a selector only on
positive evidence, from the adapter's test-file convention; ``False`` leaves
the run with the primary.

``owns_path`` is asked in the same projects, about a file: is it this ecosystem's? Yes
for a source file by its suffix, a test file, and one of ``setup_files``, by name, the
files that set its tools up (Python: ``pyproject.toml``, ``uv.lock``; node:
``package.json``, its lock file, ``tsconfig*.json``, ``*.config.*``). ``False`` claims
nothing, and the caller gives the file to the primary (:need:`DEC_ADR_045_I3`).

``failing_test_ids`` is asked by ``sweep run``: which tests failed, each named as
a selector ``commands.test_one`` takes back, so a new red can be re-run alone
and filed under that identity. ``root`` is the project root the run ran in,
for a reader that must place a printed path. Python reads pytest's short
summary (``FAILED`` and ``ERROR`` lines); Swift reads the result bundle's failed
test cases, else the console's failed case lines, as
``<bundle>/<Class>/<method>``; Dart and Flutter read the reporter's ``Failing
tests:`` list (below); node and generic answer ``None``, and the sweep files one
``suite:red`` for a red run instead of guessing at identities (ADR-010 D5).

``selector_for`` is asked by ``sweep run`` before it re-runs a new red alone:
the ``{selector}`` value that runs this one identity through the project's
``commands.test_one`` template, handed in unresolved (``None`` where none is
set). The base answer is the identity quoted as one shell word, which is what
a pytest node id or an ``-only-testing:`` selector needs. ``None`` is "this
identity cannot be re-run alone through this template", and the sweep then
keeps the red and notes that it could not be re-run alone (ADR-041 D9,
:need:`DEC_ADR_041_I5`).

``expected_failures_are_strict`` is asked only by the red-phase recorder, about
a run that exited clean with expected failures counted (``TestResult. expected_failures``). ``True`` lets it record the run as red; only the Python
adapter answers, from a literal ``strict=True`` on the selected files' ``xfail``
marks, and every other adapter says "cannot tell" (ADR-006 D5–D6).

``hazards()`` is the interesting one. It returns known ecosystem traps that the
engine surfaces as context or as pre-flight checks — cases where a command's
exit code does not mean what it appears to mean. The ``swift_xcode`` adapter
ships with several: an exit status that indicates whole test suites were
silently dropped rather than run, a destination argument whose name-based form
resolves to a device that may not exist, and a debug device build whose main
binary carries no symbols so that symbol lookups return empty for every query.

A hazard is not a rule. Rules gate transitions; hazards annotate results so
that a green is not mistaken for proof. ``parse_test_output`` returning
``passed=True`` alongside a hazard flag is how the library says "this looks
green, and here is the specific reason that might be a lie."

A hazard may be a fact about the command rather than its output (ADR-041 D6,
:need:`DEC_ADR_041_I6`). ``Hazard.command`` is a regex over the resolved
command beside ``detect`` over the output, and ``command_hazards`` answers
what a regex cannot read, such as whether an argument names a device. Every
run invariant records, a test, a coverage, a build and a lint run and every
sweep run, asks ``command_reading`` of its resolved command: the hazards it
finds mark the run as an output hazard does, so a test run carrying one fails
``test.all_pass``, a build ``build.passes``, a lint ``lint.clean`` and a sweep
leg reads ``fail``; its notes, such as "cannot tell whether a device is
named" for a command an adapter cannot read, are written on the run.
``device_named`` is set for a sweep leg whose template carries its target's
declared ``device``, so the adapter is not asked whether one is named. The
base claims nothing.

``markers`` is the ``markers`` guideline engine's question (ADR-041 D7): the
suppressions, coverage ignores and golden rewrites a file holds, each
``{kind, name, line}``, read through the adapter's own masks so a marker's
text inside a string never counts, ``None`` where the adapter cannot read the
file. ``is_generated`` says a file is its ecosystem's generator's, which sets
it aside from the marker rules. The base answers ``None`` and ``False``.

``default_commands`` has a quieter failure, and it is the one that costs most
because nothing reports it. A default names a tool; it does not guarantee the
tool is installed. The Python adapter defaults ``lint`` to a bare ``ruff check .``,
which needs ``ruff`` on PATH — where it is absent the command does not fail the
check, it fails to *spawn*, and "the linter could not run" is indistinguishable
in a report from "the linter found nothing". Five consecutive sessions in this
repository recorded lint as NOT RUN and moved on before one of them tried an
invocation that resolved. The node adapter's ``npm run lint`` has the same shape:
it assumes a script the project may never have defined.

The rule is the one ``parse_coverage`` states from the other direction — a
reading that can come back clean for the wrong reason is the one to refuse. A
project overrides the default with an invocation that resolves through a
declared, locked dependency rather than through whatever happens to be on PATH;
pinning is part of the fix, because an unpinned linter moves the finding
baseline without a change to a line of source. An unrunnable gate is worse than
an absent one: an absent gate is visibly absent, while an unrunnable one reads
as a pass.

``parse_coverage`` has a trap of its own, and it is the quiet kind. A reporter's
table layout belongs to the reporter, so a parser keyed to that layout breaks
whenever the layout legitimately varies — and it breaks by returning ``{}``,
which is indistinguishable from "nobody has measured yet". The Python adapter
required exactly two numeric columns, which is coverage.py's non-branch table;
every project setting ``branch = true`` got four, matched nothing, and could
never satisfy a coverage floor at all (BUG_011). The rule is therefore to
anchor on what the adapter does own — the source extension — and to read a
table ROW rather than a column count: the name, then whatever numeric cells
this version emits, then the first percentage. Not "anything up to the first
percentage", which reads ``pytest -v``'s per-test progress line as a
measurement; per ``Hazard.can_overstate``, a reading that can come back HIGH is
the one a parser must refuse.

``carries_executable_code`` is the other three-valued answer, and it is asked
only to explain a coverage row that is **absent**. Reporters emit nothing for
a file with no executable lines — a bare protocol, an enum of cases, a
typealias — and that silence is indistinguishable from a file the run never
measured. ``True`` and ``False`` are claims; ``None`` means "cannot tell", and a
caller deciding whether to *relax* must treat it as "do not relax", exactly as
with ``git.branch_files``. The generic adapter knows no language, so it always
answers ``None``. The two wrong answers are not symmetrical and an
implementation must prefer the first: calling an inert file live costs a
spurious block, which is visible and sends someone to look; calling a live
file inert passes unmeasured code silently.
