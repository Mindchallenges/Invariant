"""The adapter interface.

An adapter carries ecosystem knowledge the manifest should not have to spell
out: how to build, how to run one test, how to read a coverage number, and —
most usefully — which of that ecosystem's success signals are unreliable.

``hazards()`` is the part that earns the abstraction. A hazard is not a rule.
Rules gate transitions; hazards annotate a result so a green is not mistaken
for proof. When ``parse_test_output`` reports ``passed`` alongside a hazard,
the library is saying: this looks green, and here is the specific reason it
might not be.
"""

from __future__ import annotations

import fnmatch
import os
import re
import shlex
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, ClassVar


@dataclass(frozen=True)
class Hazard:
    """A way this ecosystem's success signal can lie."""

    id: str
    summary: str
    detail: str
    detect: str | None = None  # optional regex over combined output

    #: Can this hazard make a *measurement* read BETTER than reality?
    #:
    #: The two directions are not equally dangerous, so they must not be
    #: handled alike. A measurement bent low blocks work that was fine: it is
    #: visible, it is annoying, and it is self-correcting, because being
    #: blocked is what sends someone to look. A measurement bent high passes
    #: work that was never covered, silently, and nobody goes to look — which
    #: is the whole problem. So the first may be annotated and recorded; the
    #: second has to block.
    #:
    #: ``None`` means "not examined yet" and is treated as True. The default
    #: for an unclassified hazard must be the safe one, or a hazard added
    #: without thought inherits "annotate" and goes quiet.
    can_overstate: bool | None = None

    #: An optional regex over the RESOLVED command the run ran (ADR-041 D6).
    #: Some hazards are facts about the command, not its output: a run that
    #: rewrites what it compares against prints nothing to say so.
    command: str | None = None

    @property
    def may_overstate(self) -> bool:
        return self.can_overstate is not False

    def matches(self, output: str | None, command: str | None = None) -> bool:
        """Does the run's ``output`` or its resolved ``command`` carry this
        hazard? Either side ``None`` is not read."""
        on_output = (
            output is not None and bool(self.detect)
            and re.search(self.detect, output) is not None
        )
        on_command = (
            command is not None and bool(self.command)
            and re.search(self.command, command) is not None
        )
        return on_output or on_command


@dataclass
class TestResult:
    # Its name matches pytest's collection pattern; it is a result type, not a
    # test case.
    __test__ = False

    passed: bool
    exit_code: int
    #: Test CASES executed.
    total: int | None = None
    #: Failures as the ecosystem counts them. For xcodebuild that is failing
    #: ASSERTIONS, not failing test cases — one test tripping four asserts
    #: reports four. Kept in the ecosystem's own units because converting it
    #: would be inventing a number the tool did not report.
    failed: int | None = None
    #: Failing test CASES, when the adapter can distinguish them. This exists
    #: because `total` and `failed` are counted in different units, and a line
    #: reading "executed=14 failed=6" invites the reader to look for six failing
    #: tests among fourteen — there were two.
    failed_tests: int | None = None
    #: Where the counts came from: ``"console"`` (scraped from output) or
    #: ``"result_bundle"`` (read from the run's own machine-readable record).
    #: Recorded rather than assumed, so a silent fall back to scraping is
    #: visible in the evidence instead of looking like a bundle read.
    source: str = "console"
    #: The device the run actually executed on, when the source can say. Two
    #: sessions ran on a peer's simulator without either being able to tell.
    device: str | None = None
    skipped: int | None = None
    #: Tests that failed under an expected-failure marker, as the ecosystem
    #: reports them (pytest's ``N xfailed``). Not part of ``failed``: such a
    #: run exits clean, and outside the red phase that clean exit is the
    #: truth. ``None`` means not reported or not parsed, not zero.
    expected_failures: int | None = None
    hazards: list[Hazard] = field(default_factory=list)
    note: str = ""

    @property
    def trustworthy(self) -> bool:
        """Narrower than ``passed``, on purpose.

        A pass with a live hazard is not a trustworthy pass. Neither is a pass
        that executed nothing: a filter matching no tests exits clean, and
        "the suite is green" and "the suite did not run" are the same exit
        status. Treating zero-executed as trustworthy is how a run that proved
        nothing gets recorded as proof.

        ``total is None`` is not zero. It means this adapter cannot count, not
        that nothing ran; holding a missing adapter feature against a real run
        would leave the generic adapter unable to report a trustworthy pass at
        all.
        """
        return self.passed and not self.hazards and self.total != 0


@dataclass(frozen=True)
class CommandReading:
    """What an adapter read from a run's resolved command (ADR-041 D6).

    A value object (``patterns.rst#domain.value-object``): the live
    ``hazards`` the command carries, and the ``notes`` its reader wrote, such
    as "cannot tell whether a device is named" for a command it cannot read.
    A note is never a hazard: it says what could not be told.
    """

    hazards: tuple[Hazard, ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def note(self) -> str:
        """The notes as one run note, joined as a run's notes are."""
        return "; ".join(self.notes)

    def applied(self, result: TestResult) -> TestResult:
        """``result`` with this reading's hazards added, each once by id, and
        its notes joined to the result's note; ``result`` itself when there
        is nothing to add."""
        if not self.hazards and not self.notes:
            return result
        held = {hazard.id for hazard in result.hazards}
        added = [hazard for hazard in self.hazards if hazard.id not in held]
        note = "; ".join(part for part in (result.note, self.note) if part)
        return replace(result, hazards=[*result.hazards, *added], note=note)


@dataclass(frozen=True)
class Marker:
    """One marker a file holds (ADR-041 D7, the ``markers`` engine).

    A value object (``patterns.rst#domain.value-object``): its ``kind``
    (``suppression``, ``coverage_ignore`` or ``update_goldens``), its
    ``name`` (the lint it silences, the ignore's form, the setting) and the
    1-based ``line`` it sits on, where a finding about it is placed.
    """

    kind: str
    name: str
    line: int


@dataclass(frozen=True)
class Reference:
    """One project file a source file references (ADR-012 D4, ``imports``).

    ``target`` is the referenced file, project-relative in POSIX spelling, so a
    ``boundary`` rule's globs match it as they match every other declared path.
    ``line`` is the 1-based line the reference starts on, and ``text`` is that
    line without its line end: a finding's fingerprint is taken from it (D6),
    so moving the import does not make the finding new and editing it does.

    ``package`` is ``None`` for a project file. An import of a package from
    outside the project (a third-party dependency, never the standard library
    or a platform module) is the external form, :meth:`external`: ``package``
    names it as the import spells it and ``target`` is empty (ADR-033 D20). A
    boundary rule judges it only where its check names that package, so every
    other rule ignores it as it always ignored an import outside the project.
    """

    target: str
    line: int
    text: str
    package: str | None = None

    @classmethod
    def external(cls, package: str, line: int, text: str) -> Reference:
        """An import of ``package`` from outside the project, on ``line``."""
        return cls("", line, text, package)


#: The kinds of file no ecosystem's code imports through, as globs over a file's
#: name (BUG_188, DEC_ADR_012_B188): JSON, which has no include, and the bytes a
#: player or a renderer decodes. A kind that can bring in another file is not
#: here: YAML, SVG, CSS, HTML, Markdown, shell.
IMPORTLESS_FILES: frozenset[str] = frozenset({
    "*.json",
    # images
    "*.avif", "*.bmp", "*.gif", "*.heic", "*.ico", "*.jpeg", "*.jpg", "*.png",
    "*.tif", "*.tiff", "*.webp",
    # audio
    "*.aac", "*.aif", "*.aiff", "*.flac", "*.m4a", "*.mid", "*.mp3", "*.oga",
    "*.ogg", "*.opus", "*.wav",
    # video
    "*.m4v", "*.mov", "*.mp4", "*.webm",
    # fonts
    "*.otf", "*.ttc", "*.ttf", "*.woff", "*.woff2",
})


def _named_by(name: str, globs: Iterable[str]) -> bool:
    """Whether a file's name matches one of ``globs``, whatever its case."""
    return any(fnmatch.fnmatchcase(name.lower(), glob.lower()) for glob in globs)


@dataclass(frozen=True)
class LintFinding:
    """One finding a lint run printed (ADR-041 D5, ``lint_findings``).

    A value object (``patterns.rst#domain.value-object``): ``path`` is
    project-relative in POSIX spelling, so ``lint.clean`` compares it with the
    files a change touches as every other gate compares a declared path;
    ``line`` is 1-based; ``code`` is the tool's rule code and ``message`` its
    text, as printed.
    """

    path: str
    line: int
    code: str
    message: str


def placed_findings(
    rows: Iterable[tuple[str, int, str, str]], root: Path
) -> list[LintFinding] | None:
    """Findings as a tool printed them, ``(path, line, code, message)``,
    placed in the project: the one placing every ``lint_findings`` reader
    shares (ADR-041 D5, :need:`DEC_ADR_041_I2`).

    An absolute path inside ``root`` is made relative to it; one outside it
    is dropped, as is a relative path that climbs out. A relative path is read
    against ``root``, where the lint runs. One that names no file there makes
    the whole reading ``None``: a lint run from a subfolder prints paths
    relative to it, and placing them at the root would pass a finding in a
    touched file.
    """
    placed: list[LintFinding] = []
    for raw, line, code, message in rows:
        relative = placed_path(raw, root)
        if relative is None:
            continue
        if not (root / relative).is_file():
            return None
        placed.append(LintFinding(relative, line, code, message))
    return placed


def placed_path(raw: str, root: Path) -> str | None:
    """A path a tool printed, spelled project-relative in POSIX form: the one
    placing of a printed path (ADR-041 D5, D9; :need:`DEC_ADR_041_I5`).

    An absolute path inside ``root``, through its given or its resolved
    spelling, is made relative to it; a relative path is read against
    ``root``. ``None`` where the path lies outside the project, an absolute one
    under neither spelling or a relative one that climbs out. Whether the path
    names a file is each caller's to ask, with what follows from it.
    """
    bases = _root_spellings(root)
    given = Path(raw)
    spelled = os.path.normpath(given if given.is_absolute() else Path(bases[0], raw))
    for base in bases:
        if spelled == base or spelled.startswith(base.rstrip(os.sep) + os.sep):
            return Path(os.path.relpath(spelled, base)).as_posix()
    return None


def _root_spellings(root: Path) -> list[str]:
    """``root`` as given and as resolved, the given spelling first: a tool
    prints an absolute path through whichever it was started in."""
    given = os.path.normpath(os.path.abspath(root))
    resolved = os.path.normpath(Path(root).resolve())
    return [given] if resolved == given else [given, resolved]


class Adapter:
    """Base adapter. ``generic`` is this class, unmodified."""

    def __init__(self, *, docs_srcdir: Path | None = None) -> None:
        #: The source directory of invariant's own docs project, as the engine
        #: resolved it (``docs.needs.srcdir``, ADR-020 D8), or ``None`` when
        #: there is none. It is never the project's own content. An adapter
        #: imports nothing from the engine, so the value is handed in.
        self.docs_srcdir = docs_srcdir

    def self_check(self) -> list[tuple[str, bool, str]]:
        """Is the tooling this adapter depends on reachable FROM HERE?

        Not "is it installed" — reachable in the environment this process has,
        which is the environment the agent's shell has, which is frequently not
        the one a human verifying by hand has. A reader was shipped as ground
        truth and was inert on the machine it was written for, because the tool
        it calls could not be found the way the caller resolves it; the check
        that passed had been run with a variable exported by hand.

        A verification inherits its environment, and the environment is part of
        what is being asserted.
        """
        return []

    def result_bundle_counts(self, path) -> dict | None:
        """Authoritative counts from a machine-readable run artifact.

        ``None`` means this ecosystem has no such artifact, or it could not be
        read. Console output is a *rendering* of a run; where the run also
        writes a structured record, that record is the fact and the text is a
        summary of it — and scraping a summary has now been wrong twice in one
        day, in both directions.
        """
        return None

    def read_run(self, stdout: str, stderr: str, code: int, bundle=None) -> TestResult:
        """The run's outcome, preferring the structured record over the text.

        The exit status still decides ``passed``, because a build that failed
        before any test ran produces no bundle at all — the bundle can only
        speak about tests that happened.
        """
        result = self.parse_test_output(stdout, stderr, code)
        counts = self.result_bundle_counts(bundle) if bundle else None
        if not counts:
            # A bundle that exists but cannot be read is a different situation
            # from no bundle at all, and it is the dangerous one: the run wrote
            # its record and something stopped us reading it, so the counts
            # come from the parser this was meant to replace. Silence there is
            # how a "ground truth" reader stays inert for a day.
            if bundle is not None and Path(str(bundle)).exists():
                note = result.note or ""
                extra = (
                    "a result bundle was written but could not be read; counts "
                    "below are scraped from console output"
                )
                return replace(result, note=f"{note}; {extra}" if note else extra)
            return result

        note = result.note
        if code == 0 and str(counts.get("result", "")).lower() == "failed":
            note = (
                "the process exited zero but its result bundle records the run "
                "as failed — trusting the bundle"
            )
        return replace(
            result,
            total=counts.get("total", result.total),
            failed=counts.get("failed", result.failed),
            failed_tests=counts.get("failed", result.failed_tests),
            skipped=counts.get("skipped"),
            device=counts.get("device"),
            source="result_bundle",
            passed=result.passed and str(counts.get("result", "")).lower() != "failed",
            note=note,
        )

    id = "generic"
    manifest_defaults: ClassVar[dict[str, Any]] = {}

    #: Whether a coverage floor means anything for the files this adapter
    #: :meth:`claims` (ADR-015 D1). ``False`` comes with
    #: :attr:`coverage_reason`, and ``coverage.meets_floor`` answers N/A for
    #: those files naming this adapter and the reason: a stated skip, never a
    #: silent one. Every other adapter's files are held as before.
    coverage_applicable: ClassVar[bool] = True
    coverage_reason: ClassVar[str] = ""

    #: Whether this ecosystem's test, coverage and build runs load the whole
    #: machine, so that they wait for the turn all heavy runs share and are not
    #: to be typed (ADR-046 D18). One that uses a single core says ``False``.
    uses_every_core: ClassVar[bool] = True

    def claims(self, relative: Path, root: Path) -> bool:
        """Is the project file ``relative`` (under ``root``) this ecosystem's own?

        Asked only of an adapter whose coverage is not applicable, to decide
        which touched files that N/A covers. A claim sets a file aside from
        the floor, which is the relaxing direction, so it is made only on
        positive evidence. The base claims nothing.
        """
        return False

    def annotate(self, result: TestResult, root: Path) -> TestResult:
        """``result`` with what only the project's own files can add to it.

        Asked after a run is read, with the project root the run's adapter
        cannot otherwise see: a setting in the project's configuration that
        narrows what the run refuses is the project's stated choice, noted on
        the result rather than raised as a hazard (ADR-015 D1). Anything
        that can make the result lie belongs in :meth:`hazards` instead. The
        base adds nothing and returns ``result`` itself.
        """
        return result

    def init_settings(self, root: Path) -> tuple[dict[str, Any], list[str]]:
        """Settings ``init`` writes for this ecosystem in the project at ``root``.

        For what the adapter's static defaults cannot know, such as where a
        project keeps its tree. ``commands`` are named bare; ``init`` puts them
        under this ecosystem's key. The notes are printed in ``init``'s report,
        each naming a setting it could not decide and the operator should set.
        The base writes nothing.
        """
        return {}, []

    def detect(self, root: Path) -> bool:
        return False

    #: Whether this ecosystem's :meth:`detect` reads only a packaging file,
    #: which is not source, so that it gives way to another detected
    #: ecosystem whose content tree holds all its source (:meth:`yields_to`,
    #: DEC_ADR_015_B118).
    yields_to_held_content: ClassVar[bool] = False

    def holds(self, relative: Path, root: Path) -> bool:
        """Is the project file ``relative`` (under ``root``) part of this
        ecosystem's content tree, its code included?

        Asked by another detected adapter's :meth:`yields_to`, so it only
        decides detection; :meth:`claims` decides coverage. The base holds
        nothing.
        """
        return False

    def yields_to(self, root: Path, others: Sequence[Adapter]) -> bool:
        """Does this detected ecosystem give way to the ``others`` detected
        beside it, so that the registry drops it (DEC_ADR_015_B118)?

        Only an adapter that sets :attr:`yields_to_held_content` yields, and
        only when the project has at least one of its source files and each
        is held by one of ``others``. A project with none keeps it: there is
        nothing to hold.
        """
        if not self.yields_to_held_content or not others:
            return False
        root = Path(root)
        found = False
        for path in self._project_sources(root):
            relative = path.relative_to(root)
            if not any(other.holds(relative, root) for other in others):
                return False
            found = True
        return found

    #: Directories a project's own source never lives in.
    _NOT_SOURCE_DIRS: ClassVar[frozenset[str]] = frozenset({"__pycache__", "node_modules"})

    def _project_sources(self, root: Path) -> Iterator[Path]:
        """The project's files this ecosystem calls source, walked from
        ``root``: never inside the docs project (:attr:`docs_srcdir`), a
        directory whose name starts with a dot, a cache, ``node_modules`` or
        a virtual environment (a directory holding ``pyvenv.cfg``)."""
        skipped = Path(self.docs_srcdir).resolve() if self.docs_srcdir is not None else None
        for directory, subdirs, files in os.walk(root):
            here = Path(directory)
            subdirs[:] = sorted(
                name
                for name in subdirs
                if not name.startswith(".")
                and name not in self._NOT_SOURCE_DIRS
                and not (here / name / "pyvenv.cfg").is_file()
                and (here / name).resolve() != skipped
            )
            yield from self.source_files([here / name for name in sorted(files)])

    def default_commands(self) -> dict[str, str | None]:
        return dict(self.manifest_defaults.get("commands", {}))

    def parse_test_output(self, stdout: str, stderr: str, code: int) -> TestResult:
        combined = f"{stdout}\n{stderr}"
        live = [h for h in self.hazards() if h.matches(combined)]
        return TestResult(passed=code == 0, exit_code=code, hazards=live)

    def parse_coverage(self, raw: str) -> dict[str, float]:
        return {}

    def owns_selector(self, selector: str) -> bool:
        """Does this test selector name something in this ecosystem? (ADR-013 D2)

        Asked only where a manifest declares more than one ecosystem, to route
        a scoped run to the ecosystem whose command and adapter it belongs to.
        Answered from the adapter's own test-file convention
        (:meth:`is_test_file`), read off the selector as a path, so the run
        path and coverage classification cannot disagree about whose a test
        is. Not from :meth:`source_files`: the base answer there keeps every
        path, and a generic adapter claiming every selector would make every
        run ambiguous. ``False`` claims nothing: a selector no adapter claims
        runs as the primary's, so only positive evidence moves a run.
        """
        return self.is_test_file(Path(selector)) is True

    #: The files, by name, that set this ecosystem's tools up: what they say
    #: decides what its suite runs and measures.
    setup_files: ClassVar[tuple[str, ...]] = ()

    def owns_path(self, path: Path) -> bool:
        """Is this file this ecosystem's? (DEC_ADR_045_I3)

        ``path`` is spelled from the project's root. Asked where a project
        declares several ecosystems, so that a gate reads a file's evidence
        from the suite that tests it: a source file by its suffix, a test file
        by the adapter's own convention, and one of :attr:`setup_files`. Not
        from :meth:`source_files`, for :meth:`owns_selector`'s reason: an
        adapter that knows no suffix keeps every path there, and owns none
        here. ``False`` claims nothing, and the caller gives the file to the
        primary.
        """
        path = Path(path)
        return (
            path.suffix in self.source_suffixes
            or self.is_test_file(path) is True
            or _named_by(path.name, self.setup_files)
        )

    def join_selectors(self, selectors: Sequence[str]) -> str | None:
        """How this ecosystem spells SEVERAL selectors in one `{selector}` slot.

        ``None`` means it cannot, and the caller must REFUSE rather than run a
        narrower scope than was asked for. A repeated ``--selector`` used to
        keep only the last one, so the run reported a healthy green for a scope
        nobody asked for and nothing was printed about the discarded flag
        (BUG_031). Of the three possible behaviours — run both, refuse, discard
        one — the discard is the only one that leaves the caller believing
        something was covered.

        The base answer is deliberately narrow. ``commands.test_one`` is a
        template a project may have overridden, and whether several selectors
        are a space-separated list of positional arguments or a repeated FLAG
        is a fact about the tool the template invokes. Guessing wrong builds a
        well-formed command against the wrong scope, which is the defect this
        exists to close, one layer along.
        """
        selectors = list(selectors)
        return selectors[0] if len(selectors) == 1 else None

    def test_scope_of(self, extra_tokens: Sequence[str]) -> str | None:
        """Is a run of the configured suite with these extra tokens the WHOLE suite?

        Asked by ``sweep.no_full_run`` at the hook (ADR-010 D5), about a shell
        call whose leading tokens are the project's own ``commands.test`` or
        ``commands.coverage`` template; ``extra_tokens`` is what followed.
        ``"full"`` claims the call runs everything the template runs,
        ``"scoped"`` claims it runs a subset, and ``None`` is "cannot tell".

        Only ``"full"`` makes the rule fire, so the two wrong answers are not
        symmetrical: a false ``"full"`` refuses a legitimate scoped run, which
        is visible and one override away, while a missed full run costs time
        and passes nothing it should not. So ``"full"`` is claimed only on
        positive evidence. The base answer knows no runner: nothing extra is
        the template itself, and anything else is doubt.
        """
        return "full" if not list(extra_tokens) else None

    def failing_test_ids(
        self, stdout: str, stderr: str, bundle=None, *, root: Path | None = None
    ) -> list[str] | None:
        """Which tests a run failed, each named so ``commands.test_one`` can re-run it.

        Asked by the sweep (ADR-010 D5), which re-runs each new red alone and
        files it under this identity: an identity :meth:`selector_for` turns
        into the ``{selector}`` that runs that test alone. ``bundle`` is the
        run's result bundle, where the ecosystem writes one. ``root`` is the
        project root the run ran in, for a reader that must place a path the
        tool printed (:func:`placed_path`); ``None`` where it is not known.

        ``None`` is "cannot read identities here", and the sweep then files one
        ``suite:red`` key for the run instead of a key per test. An empty list
        is "this output names no failing test", which a red run turns into the
        same ``suite:red``. The base answer knows no runner: ``None``.
        """
        return None

    def selector_for(self, test_id: str, template: str | None) -> str | None:
        """The ``{selector}`` value that re-runs one failing test alone.

        Asked by the sweep before it re-runs a new red (ADR-041 D9), about an
        identity :meth:`failing_test_ids` read. ``template`` is the project's
        unresolved ``commands.test_one`` template for this ecosystem, ``None``
        where none is set: whether a selector fits it is a fact about the tool
        it invokes, which a project may have replaced with a script.

        ``None`` is "this identity cannot be re-run alone through this
        template", and the sweep then keeps the red and says so. The base
        answer is the identity quoted as one shell word, which is what a
        pytest node id or an ``-only-testing:`` selector needs, so every
        adapter that names identities as selectors keeps it.
        """
        return shlex.quote(test_id)

    #: The file suffixes this ecosystem's source files carry: the one list
    #: :meth:`source_files` filters on and :meth:`source_globs` spells. Empty
    #: is "this adapter knows no suffix", and every file is then a source file.
    source_suffixes: ClassVar[frozenset[str]] = frozenset()

    def source_files(self, changed: list[Path]) -> list[Path]:
        """Narrow a changed-file list to this ecosystem's source files."""
        if not self.source_suffixes:
            return list(changed)
        return [p for p in changed if p.suffix in self.source_suffixes]

    def source_globs(self) -> tuple[str, ...]:
        """The project globs this ecosystem's source files match, sorted:
        what the default guidelines apply to (ADR-032 D4). Empty where the
        adapter knows no suffix."""
        return tuple(f"**/*{suffix}" for suffix in sorted(self.source_suffixes))

    def test_globs(self) -> tuple[str, ...]:
        """The globs, relative to a plug-in's root, that this ecosystem's test
        files match: :meth:`is_test_file`'s convention spelled for the one
        glob matcher, whose ``*`` crosses ``/`` and whose glob also names
        everything beneath it. :meth:`source_globs`' sibling: they fill the
        plugins block's kit ``tests`` part (ADR-033 D6, DEC_ADR_033_I1).
        Empty where the adapter knows no convention."""
        return ()

    def carries_executable_code(
        self, path: Path, relative: Path | None = None
    ) -> bool | None:
        """Does this file contribute lines a coverage tool could measure?

        Asked only to explain an ABSENT coverage row. Reporters emit nothing
        for a file with no executable lines — a bare protocol, an enum of
        cases, a typealias — and that silence is indistinguishable from a
        file the run never measured. The two need opposite handling: the
        first is vacuously fine, the second is the thing a coverage floor
        exists to catch.

        **Two spellings, and which one answers which question.** ``path`` is
        resolvable: an implementation that needs the file's CONTENTS opens it.
        ``relative`` is the same file spelled against the project root, and is
        the only spelling a DIRECTORY convention may be read from — an absolute
        path carries components above the project that the project does not
        own, so a checkout sitting inside a directory named `*.docc` would
        otherwise decide the answer for every file underneath it (BUG_042).
        ``relative`` is ``None`` when the caller could not supply one, and an
        implementation whose answer depends on the directory convention must
        then answer ``None``: the fail-safe direction relaxes nothing, and
        reading the absolute spelling instead is the defect itself.

        This obligation used to live only as a comment at ONE call site in
        another layer, protecting :meth:`is_test_file` and not this method. A
        guarantee written where the implementer cannot see it is one the next
        ancestor-scanning rule inherits by luck.

        ``None`` means "cannot tell", and carries the same obligation as
        :func:`git.branch_files`' ``None`` — a caller deciding whether to
        RELAX must treat it as "do not relax". The generic adapter knows no
        language, so it always answers ``None``.

        The two wrong answers are not symmetrical, and an implementation
        must prefer the first: claiming an inert file has code costs a
        spurious block, which is visible and sends someone to look; claiming
        a live file is inert passes unmeasured code silently.
        """
        return None

    #: The guideline engines this adapter answers for (ADR-012 D4), a subset
    #: of ``mask`` (:meth:`lexical_mask`), ``imports`` (the import graph a
    #: ``boundary`` rule reads) and ``markers`` (:meth:`markers`, ADR-041 D7). ``guidelines.ruleset_valid`` refuses a rule
    #: that needs an engine no configured adapter offers, so a rule is never
    #: evaluated over raw text in place of the masked text it asked for. The
    #: base offers none.
    guideline_engines: ClassVar[frozenset[str]] = frozenset()

    def lexical_mask(self, relative: Path, text: str, keep: str) -> str | None:
        """``text`` with every region outside ``keep`` blanked in place.

        ``keep`` is one of :data:`LEXICAL_REGIONS`: ``code``, ``comments`` or
        ``strings``. The answer has the same lines and columns as ``text``, so
        a pattern rule's match is reported where it is in the file (ADR-012
        D4). ``relative`` is the project-relative path, which says whose
        language the file is written in.

        ``None`` for a file outside this adapter's ecosystem, and for one it
        cannot read to the end. Adapters stack and the first answer wins, so
        an answer for a file in another language is the defect BUG_103 was:
        one lexer reading another's quotes and comments. ``None`` relaxes
        nothing. A rule that needs a mask and gets none cannot be answered for
        that file, which is the opposite of matching the raw text, a silent
        widening of what the rule reads. The base answers ``None``.
        """
        return None

    def references(self, path: Path, relative: Path, root: Path) -> list[Reference] | None:
        """Every project file ``path`` imports, one :class:`Reference` each.

        The ``imports`` engine's question (ADR-012 D4, the check-kind
        amendment): a ``boundary`` rule reads which project files a changed
        file references. ``path`` is the file to read, ``relative`` its
        project-relative path, which says whose language it is and where it
        sits in its packages, and ``root`` the project tree imports resolve
        against.

        An import of a standard-library or platform module is not reported.
        One of a third-party package is reported in the external form
        (:meth:`Reference.external`, ADR-033 D20), which only a derived
        plug-in rule judges; every other rule leaves it outside the kind
        (DN-A2). An empty list is a file that imports nothing of the
        project's. ``None`` is a file this adapter cannot answer for: one
        outside its ecosystem, one it cannot read or parse, or one whose
        project import does not resolve. When no adapter answers, a boundary
        rule fails as unanswerable, never passes, for the reason a pattern
        rule without a mask does, unless :meth:`can_import` says the file's
        kind cannot import. The base answers ``None``; an adapter that answers
        lists ``imports`` in :attr:`guideline_engines`.
        """
        return None

    #: The kinds of file that cannot bring in another file's code, as globs
    #: over the file's name. An adapter adds its ecosystem's to the shared ones
    #: (BUG_188, DEC_ADR_012_B188). A kind left out stays unanswerable, so one
    #: is added only on a fact about its format.
    importless_files: ClassVar[frozenset[str]] = IMPORTLESS_FILES

    #: The kinds beside :attr:`source_suffixes` that this ecosystem's tools
    #: bring in code or settings through, as globs over the file's name. They
    #: win over :attr:`importless_files`, any adapter's.
    importing_files: ClassVar[frozenset[str]] = frozenset()

    def can_import(self, relative: Path) -> bool | None:
        """Can a file of this kind bring in another file's code?

        Asked when no adapter answered :meth:`references`, to tell a file
        that has no references from one whose references nobody could read
        (BUG_188, DEC_ADR_012_B188). ``True`` for a source file of this
        ecosystem and for a kind in :attr:`importing_files`, ``False`` for one
        in :attr:`importless_files`, ``None`` for a kind this adapter does not
        know. The kind is read from the name; the file is not opened.

        The two wrong answers are not symmetrical: a kind wrongly left out
        costs a visible failure, and one wrongly called importless passes an
        import nobody read. So ``None`` relaxes nothing, and among stacked
        adapters one ``True`` outvotes every ``False``.
        """
        relative = Path(relative)
        if relative.suffix in self.source_suffixes or _named_by(
            relative.name, self.importing_files
        ):
            return True
        return False if _named_by(relative.name, self.importless_files) else None

    def executable_text(self, relative: Path, source: str) -> str | None:
        """This source with everything a coverage tool ignores removed.

        ``relative`` is the file's project-relative path. An adapter answers
        only for a file of its own ecosystem and ``None`` for every other:
        adapters stack and the first answer wins, and a Swift reducer reading
        a Python or TypeScript file took ``'http://a'`` for a string opener
        followed by a comment, so a real edit compared equal (BUG_103).

        The third fact a coverage floor needs and cannot derive. Comparing
        two revisions of a file through this answers a question the raw diff
        cannot: did this change alter any line a coverage run could measure?
        A change that only rewrote comments moved no number and can move
        none, so holding it to the floor asks for work that cannot affect
        the thing being demanded — the shape that turns a gate into
        something people force past.

        Returns the reduced text, or ``None`` for "cannot tell". ``None``
        carries the same obligation as :meth:`carries_executable_code`'s and
        :meth:`measured_scope`'s: a caller deciding whether to RELAX must
        treat it as "do not relax". The generic adapter knows no comment
        syntax, so it always answers ``None``.

        The asymmetry points the same way as :meth:`measured_scope`'s,
        because this answer too is used to SHRINK what is demanded: reducing
        too little costs a spurious block, reducing too much calls a real
        code change cosmetic and passes it unmeasured. An implementation
        that cannot parse the file must answer ``None`` rather than its best
        guess — and must never strip anything a coverage tool would count,
        which is why a string literal is reduced but not removed.
        """
        return None

    def measured_scope(self, root: Path) -> list[Path] | None:
        """Which directories this project's coverage reporter is scoped to.

        The second fact a coverage floor needs and cannot derive. A file may
        have no row for a reason that has nothing to do with the file: the
        reporter was CONFIGURED never to look at it. A Python project setting
        ``[tool.coverage.run] source`` to its package directory can never
        produce a row for a test file, so demanding one is a gate no work can
        clear — which is how an enforced gate becomes a gate people route
        around with ``--force`` (BUG_019).

        Returns absolute directories, or ``None`` for "cannot tell". ``None``
        carries the same obligation as :meth:`carries_executable_code`'s: a
        caller deciding whether to RELAX must treat it as "do not relax".

        The two wrong answers are again asymmetrical, and the asymmetry points
        the other way here, because this answer is used to SHRINK what is
        demanded. An overstated scope costs a spurious block; an understated
        one excuses a file the reporter really does measure, and passes
        unmeasured code silently. So an implementation that cannot resolve
        every configured entry must answer ``None`` rather than the part of
        the scope it managed to work out.
        """
        return None

    def source_areas(
        self, root: Path, tracked: Sequence[Path] | None = None
    ) -> list[Path] | None:
        """The project's source areas, each a directory an architecture doc
        should name (ADR-016 D2).

        The base answer is the directories one level below each
        :meth:`measured_scope` root that hold a file :meth:`source_files`
        accepts. With no scope, it is the top-level directories holding such
        a file among ``tracked``, the project-relative files git tracks,
        which the caller hands in because an adapter asks git nothing. A
        directory whose name starts with a dot is never an area.

        Returns absolute directories, sorted, or ``None`` for "cannot tell",
        which the assessment reports as a gap rather than passing empty.
        """
        scope = self.measured_scope(root)
        if scope is not None:
            return [
                child
                for base in scope
                for child in sorted(base.iterdir() if base.is_dir() else ())
                if child.is_dir()
                and not child.name.startswith(".")
                and self.source_files(
                    sorted(p for p in child.rglob("*") if p.is_file())
                )
            ]
        if tracked is None:
            return None
        tops = {
            path.parts[0]
            for path in self.source_files([Path(p) for p in tracked])
            if len(path.parts) > 1 and not path.parts[0].startswith(".")
        }
        return [root / name for name in sorted(tops)]

    def is_test_file(self, path: Path) -> bool | None:
        """Is this file part of the test suite rather than the code under test?

        ``path`` is the PROJECT-RELATIVE spelling. This question is answered
        from the directory convention, and only the project's own layout
        carries that fact — see :meth:`carries_executable_code` for the
        spelling rule and for what happened when a sibling rule was written
        without it.

        Asked for the same reason as :meth:`carries_executable_code` and
        answered on the same terms — to explain an ABSENT coverage row. A test
        file is full of executable lines, so that method cannot answer this
        question honestly; what makes a test file different is that it is what
        *measures*, not what is measured. :meth:`measured_scope` answers the
        configured half of the question — where the reporter was told to look —
        and this method answers the conventional half for projects whose
        configuration the adapter cannot read: the usual coverage
        configuration (``source = ["src/..."]`` and its equivalents) is
        defined never to produce a row for a test file. Demanding a row anyway
        is a gate no amount of work can clear.

        ``None`` means "cannot tell" and relaxes nothing, exactly as there. An
        adapter must answer ``None`` for a file outside its own ecosystem
        rather than guess, because adapters stack and the first real answer
        wins.

        The two wrong answers are not symmetrical and an implementation must
        prefer the second: calling a test file production costs a spurious
        block, which is visible; calling a production file a test sets it
        aside and passes unmeasured code silently. So implementations anchor
        on naming conventions the ecosystem actually enforces, never on the
        substring "test" appearing somewhere in a path.
        """
        return None

    def expected_failures_are_strict(
        self, root: Path, selectors: Sequence[str]
    ) -> bool | None:
        """Is every expected-failure marker the selected tests carry STRICT?

        Asked by the red-phase recorder about a run that exited clean with
        expected failures on it (BUG_066). A strict marker fails the suite when
        the expected failure stops occurring, so a strict expected failure that
        fails is the committed form of a red test, and the recorder may count
        it as one. A non-strict marker is a tolerance — a known-broken test
        allowed to stay broken — and is not proof of anything.

        ``True`` lets the recorder read the run as red; ``False`` and ``None``
        ("cannot tell") both leave it recorded as it exited. The wrong answers
        are not symmetrical: calling a loose marker strict manufactures proof,
        which is the direction that must never happen; calling a strict marker
        unknown costs the reproducer one unwrapped red run.

        The generic adapter knows no test framework and answers ``None``. So
        do ``node`` and ``swift_xcode``, deliberately: Jest's ``test.failing``
        and XCTest's ``XCTExpectFailure`` have strict semantics of their own,
        but neither adapter parses them, and an answer would be a guess. In
        those ecosystems record the red run with the wrapper off, then wrap.
        """
        return None

    def hazards(self) -> list[Hazard]:
        return []

    def command_hazards(self, command: str, *, device_named: bool = False) -> CommandReading:
        """What this ecosystem reads from a run's resolved ``command`` that a
        regex cannot (ADR-041 D6): a question about its arguments, such as
        whether one names a device. Asked through :meth:`command_reading`.

        ``device_named`` says the run's template carries its target's
        declared device, so whether one is named is already held and is not
        asked. The base answer claims nothing.
        """
        return CommandReading()

    def command_reading(self, command: str, *, device_named: bool = False) -> CommandReading:
        """The one reading of a run's resolved command every run site asks
        (ADR-041 D6, ``patterns.rst#gof.template-method``): the hazards whose
        :attr:`Hazard.command` matches it, then :meth:`command_hazards`'
        answer, each hazard once by id. Not overridden: an adapter answers
        through its hazards and :meth:`command_hazards`.
        """
        live = [hazard for hazard in self.hazards() if hazard.matches(None, command)]
        answer = self.command_hazards(command, device_named=device_named)
        held = {hazard.id for hazard in live}
        live += [hazard for hazard in answer.hazards if hazard.id not in held]
        return CommandReading(hazards=tuple(live), notes=answer.notes)

    def markers(self, relative: Path, text: str) -> list[Marker] | None:
        """Every marker the file ``relative`` holds, for the ``markers``
        guideline engine (ADR-041 D7): its suppressions, coverage ignores and
        golden rewrites, each a :class:`Marker`.

        Read through the adapter's own comment and string reader, so a
        marker's text inside a string never counts. ``None`` for a file
        outside this ecosystem and for one it cannot read: a markers rule
        then fails as unanswerable, never passes. An adapter that answers
        lists ``markers`` in :attr:`guideline_engines`. The base answers
        ``None``.
        """
        return None

    def is_generated(self, relative: Path, text: str) -> bool:
        """Did this ecosystem's generator write the file ``relative``, by the
        header its convention puts there (ADR-041 D7, ruling 11)? Such a file
        is set aside from the marker rules and named. Setting aside relaxes,
        so only positive evidence answers ``True``; the base answers
        ``False``.
        """
        return False

    def lint_findings(
        self, stdout: str, stderr: str, root: Path
    ) -> list[LintFinding] | None:
        """The findings a lint run printed, each placed in the project
        (ADR-041 D5): asked by the pipeline domain of the ecosystem whose lint
        ran, and read by ``lint.clean`` against the files a change touches.

        ``None`` is "cannot read where": ``lint.clean`` then reads the run's
        exit status. A reader answers it for any output it cannot account
        for, so a line it does not know never hides a finding. An empty list
        is "this output names no finding". ``root`` is where the lint ran;
        :func:`placed_findings` places each path against it. The base answer
        knows no tool: ``None``.
        """
        return None


#: The regions a lexical mask can keep (ADR-012 D4). A pattern rule's fourth
#: scope, ``any``, reads the text unmasked and never asks for one.
LEXICAL_REGIONS = ("code", "comments", "strings")


def masked(text: str, regions: Sequence[tuple[str, int, int]], keep: str) -> str:
    """``text`` with every region not of kind ``keep`` blanked in place.

    ``regions`` are ``(kind, start, end)`` character offsets that cover the
    text. Blanking replaces each character with a space and leaves line ends
    alone, so the result has the same lines and the same columns: a match in
    the mask is a match at the same place in the file.
    """
    if keep not in LEXICAL_REGIONS:
        raise ValueError(
            f"a lexical mask keeps one of {', '.join(LEXICAL_REGIONS)}, not {keep!r}; "
            "a rule reading any region reads the text unmasked"
        )
    out: list[str] = []
    for kind, start, end in regions:
        chunk = text[start:end]
        out.append(chunk if kind == keep else _LINE_BODY.sub(" ", chunk))
    return "".join(out)


#: Every character a blanked region replaces: anything but a line end.
_LINE_BODY = re.compile(r"[^\r\n]")
