"""Dart and Flutter adapters (ADR-019).

One ecosystem, two runners. A pure Dart package runs `dart test`, and a
package depending on the Flutter SDK runs `flutter test`. Both print the same
`package:test` reporter and both write the same lcov report, so everything
past the default commands is shared: :class:`FlutterAdapter` differs from
:class:`DartAdapter` only in what it runs and in how it is detected.
"""

from __future__ import annotations

import posixpath
import re
import shlex
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, ClassVar

import yaml

from .base import (
    IMPORTLESS_FILES,
    Adapter,
    CommandReading,
    Hazard,
    LintFinding,
    Marker,
    Reference,
    TestResult,
    masked,
    placed_path,
)
from .dart_imports import dart_references
from .dart_lint import analyzer_findings
from .dart_markers import OPTIONS_FILE, options_markers, source_markers

#: `docs` defaults shared by both runners, as every shipped adapter gives.
_DOCS = {"format": "markdown", "diagrams": "mermaid"}

#: Directories the Dart toolchain treats as tests rather than as the package:
#: `test/` is what `dart test` and `flutter test` run, `integration_test/` and
#: `test_driver/` are Flutter's device-test homes.
_TEST_DIRS = frozenset({"test", "integration_test", "test_driver"})

#: Folders whose packages are never source areas: the test homes, and
#: `tool/`, where pub's conventions put a package's own tooling (ADR-041 D8).
_NOT_AREAS = _TEST_DIRS | {"tool"}


class DartAdapter(Adapter):
    """A pure Dart package: `dart test`, `dart analyze`."""

    id = "dart"

    # The coverage run writes its lcov report inside the per-run
    # {result_bundle} directory, which the pipeline clears before every run,
    # and the report leg reads it from there. A fixed `coverage/lcov.info`
    # outlives a run that failed before writing it, and the report leg would
    # then publish the previous run's numbers as this one's.
    manifest_defaults: ClassVar[dict[str, Any]] = {
        "commands": {
            "build": None,
            "test": "dart test",
            "test_one": "dart test {selector}",
            "lint": "dart analyze",
            "coverage": "dart test --coverage-path={result_bundle}/lcov.info",
            "coverage_one": "dart test --coverage-path={result_bundle}/lcov.info {selector}",
            "coverage_report": "cat {result_bundle}/lcov.info",
        },
        "docs": _DOCS,
    }

    def detect(self, root: Path) -> bool:
        return (root / "pubspec.yaml").is_file() and not _uses_flutter(root)

    #: Every `.dart` file is a source file, generated ones included. A
    #: `*.g.dart` or `*.freezed.dart` file is still code the reporter
    #: measures when a test loads it, so it is not set aside here. A
    #: generator that marks its output `// coverage:ignore-file` (freezed
    #: does) gets no row, and :meth:`carries_executable_code` explains that
    #: absence. Any other generated file is the project's to exempt, through
    #: `methodology.gates.coverage_exclude`, where the exemption is named.
    source_suffixes: ClassVar[frozenset[str]] = frozenset({".dart"})

    #: The lexical mask (ADR-041 D8, DEC_ADR_041_I4) and the import graph
    #: (ADR-032 D3, DEC_ADR_032_I5), each for ``.dart`` only, and the markers
    #: of ``.dart`` and ``analysis_options.yaml`` (ADR-041 D7, DEC_ADR_041_I6).
    guideline_engines: ClassVar[frozenset[str]] = frozenset({"mask", "imports", "markers"})

    #: A package's files that cannot import (BUG_188, DEC_ADR_012_B188): ARB
    #: words, the pubspec, which names packages and no library, the
    #: localisation generator's settings, and the documents pub's layout names.
    #: ``analysis_options.yaml`` (``include:``) and ``build.yaml`` (``import:``)
    #: bring in other files, so they are not here.
    importless_files: ClassVar[frozenset[str]] = IMPORTLESS_FILES | {
        "*.arb", "pubspec.yaml", "l10n.yaml", "README.md", "CHANGELOG.md", "LICENSE",
    }

    def lexical_mask(self, relative: Path, text: str, keep: str) -> str | None:
        """Dart's comments and strings, read by :func:`_dart_regions`.

        ``None`` for a file that is not ``.dart`` and for text the reader
        cannot finish, so a string running to the end never masks the rest
        of the file as one string.
        """
        if Path(relative).suffix != ".dart":
            return None
        regions, finished = _dart_regions(text)
        return masked(text, regions, keep) if finished else None

    def markers(self, relative: Path, text: str) -> list[Marker] | None:
        """A ``.dart`` file's markers, through its comments-only and code-only
        masks, and an ``analysis_options.yaml``'s, read as YAML
        (``adapters/dart_markers``, ADR-041 D7). ``None`` for any other file
        and for one neither reader can finish."""
        relative = Path(relative)
        if relative.name == OPTIONS_FILE:
            return options_markers(text)
        comments = self.lexical_mask(relative, text, "comments")
        code = self.lexical_mask(relative, text, "code")
        if comments is None or code is None:
            return None
        return source_markers(comments, code)

    def is_generated(self, relative: Path, text: str) -> bool:
        """A ``.dart`` file whose first non-blank line carries build_runner's
        header (ADR-041 D7, ruling 11)."""
        if Path(relative).suffix != ".dart":
            return False
        first = next((line for line in text.splitlines() if line.strip()), "")
        return _GENERATED in first

    def executable_text(self, relative: Path, source: str) -> str | None:
        """For ``.dart`` only: comments and layout dropped, strings kept
        (:func:`_dart_executable_text`)."""
        if Path(relative).suffix != ".dart":
            return None
        return _dart_executable_text(source)

    def source_areas(
        self, root: Path, tracked: Sequence[Path] | None = None
    ) -> list[Path] | None:
        """The areas pub's layout gives each package (ADR-041 D8).

        The packages are the root package and every member of its pub
        workspace (:func:`_workspace_packages`). Each answers the
        subdirectories of its ``lib/src/`` holding a ``.dart`` file, or, with
        none, its ``lib`` when that holds one. A package's ``test``, ``tool``
        and ``bin`` are never areas. ``None`` when a ``pubspec.yaml`` cannot
        be read or the workspace does not resolve. ``tracked`` is not read:
        the layout answers.
        """
        packages = _workspace_packages(Path(root))
        if packages is None:
            return None
        return sorted({area for package in packages for area in _package_areas(package)})

    def references(self, path: Path, relative: Path, root: Path) -> list[Reference] | None:
        """The project files a ``.dart`` file's directives name.

        ``import``, ``export`` and ``part``, read up to the first declaration
        and resolved through the project's own ``pubspec.yaml`` names and
        relative URIs (``adapters/dart_imports``). ``dart:`` and other
        packages are outside the project; anything that cannot be resolved,
        and any file that is not ``.dart``, answers ``None``.
        """
        if Path(relative).suffix != ".dart":
            return None
        return dart_references(Path(path), Path(relative), Path(root))

    def test_globs(self) -> tuple[str, ...]:
        """:meth:`is_test_file`'s test directories, which `dart test` and
        `flutter test` collect from."""
        return tuple(sorted(_TEST_DIRS))

    def is_test_file(self, path: Path) -> bool | None:
        """The layout `dart test` and `flutter test` themselves enforce.

        A file under `test/`, `integration_test/` or `test_driver/` is a test
        or its support code, and a `*_test.dart` file is what the runner
        collects. Everything under `lib/` is the package's library, whatever
        it is called, because that is what other code imports: the first of
        `lib` or a test directory along the path decides. Matching "test"
        anywhere would claim `lib/src/latest.dart`.
        """
        if path.suffix != ".dart":
            return None
        for part in path.parts[:-1]:
            if part == "lib":
                return False
            if part in _TEST_DIRS:
                return True
        return path.name.endswith("_test.dart")

    def join_selectors(self, selectors: Sequence[str]) -> str | None:
        """`dart test` and `flutter test` take test paths positionally."""
        return " ".join(selectors)

    def failing_test_ids(
        self, stdout: str, stderr: str, bundle=None, *, root: Path | None = None
    ) -> list[str] | None:
        """The reporter's closing ``Failing tests:`` list (ADR-041 D9).

        Each entry, ``<path>: <full name>``, is the identity
        ``<project-relative path>::<full name>``; the full name is a group's
        name joined to its test's by a space, as ``--name`` matches it.
        ``flutter test`` prints the path absolute, and it is made relative to
        ``root``. One outside the project, one naming no file there (a run
        started in a package folder prints paths relative to that folder), an
        entry of another shape, a list naming nothing, or no ``root`` to place
        against: the whole run is ``None``. Every list in the output is read,
        each identity once. With no list, ``[]`` only where the closing lines
        read count no failure; otherwise ``None``.
        """
        text = _ANSI.sub("", f"{stdout}\n{stderr}").replace("\r", "\n")
        lists = [_listed(text, header.end()) for header in _FAILING_HEADER.finditer(text)]
        if not lists:
            closing = list(_SUMMARY.finditer(text))
            clean = bool(closing) and not any(int(m.group("failed") or 0) for m in closing)
            return [] if clean else None
        if root is None or any(not entries for entries in lists):
            return None
        found: dict[str, None] = {}
        for raw, name in (entry for entries in lists for entry in entries):
            relative = placed_path(raw, root)
            if relative is None or not (Path(root) / relative).is_file():
                return None
            found.setdefault(f"{relative}::{name}", None)
        return list(found)

    def selector_for(self, test_id: str, template: str | None) -> str | None:
        """``<path> --name '^<name>$'``, for a ``test_one`` led by
        ``dart test`` or ``flutter test`` (ADR-041 D9).

        The name is escaped by Dart's regular-expression rules and anchored,
        so it matches that test's full name and no other; ``--plain-name``
        matches a substring and would also run ``<name> 2``. Path and pattern
        are each quoted for the shell. ``None`` for a template led by anything
        else, such as a script taking package folders, which a test-file
        selector would not select, and for an identity not of the form
        :meth:`failing_test_ids` names.
        """
        if not _led_by_a_dart_runner(template):
            return None
        match = _IDENTITY.fullmatch(test_id)
        if match is None:
            return None
        pattern = "^" + _REGEX_SYNTAX.sub(r"\\\g<0>", match.group("name")) + "$"
        return f"{shlex.quote(match.group('path'))} --name {shlex.quote(pattern)}"

    def test_scope_of(self, extra_tokens: Sequence[str]) -> str | None:
        """``dart test`` and ``flutter test``'s narrowing arguments, and
        nothing guessed (ADR-041 D9).

        A positional path and ``--name``, ``--plain-name``, ``--tags`` and
        ``--exclude-tags`` (``-n``, ``-N``, ``-t``, ``-x``) select a subset:
        ``"scoped"``. Only ``--reporter``, ``--coverage-path`` and
        ``--concurrency`` (``-r``, ``-j``) with their values, ``--no-pub`` and
        ``--coverage`` leave the run ``"full"``. ``dart test``'s
        ``--coverage`` takes a folder where ``flutter test``'s is a flag, so a
        bare word straight after it is neither: doubt. Any other option is
        doubt, and so is a bare word straight after it, which may be its value.
        """
        tokens = list(extra_tokens)
        doubt = unread_next = False
        index = 0
        while index < len(tokens):
            token = tokens[index]
            index += 1
            if not token.startswith("-"):
                if not unread_next:
                    return "scoped"
                doubt, unread_next = True, False
                continue
            unread_next = False
            name, attached = _option_name(token)
            if name in _DART_TEST_NARROWING:
                return "scoped"
            if name in _DART_TEST_KEEPS_WITH_VALUE:
                if not attached:
                    doubt = doubt or index >= len(tokens)
                    index += 1
                continue
            if name == "--coverage":
                unread_next = not attached
                continue
            if token in _DART_TEST_KEEPS_FLAG:
                continue
            doubt, unread_next = True, not attached
        return None if doubt else "full"

    def carries_executable_code(
        self, path: Path, relative: Path | None = None
    ) -> bool | None:
        """``False`` for a `.dart` file no lcov record can exist for.

        Two shapes, both observed against `dart test --coverage-path`:

        - a file marked `// coverage:ignore-file`, which the reporter drops;
        - a file holding only directives (`library`, `import`, `export`,
          `part`), typedefs, plain enums, and classes or mixins whose members
          are all abstract signatures. None of them compiles to a line the VM
          can hit, so the report has no record for them, and a barrel file or
          a port interface would otherwise hold a floor no test can meet.

        Anything else, and any file the reader cannot finish, is ``None``.
        The answer is read from the contents only, so ``relative`` is unused.
        """
        if path.suffix != ".dart":
            return None
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError, ValueError):
            return None
        read = _dart_code(text)
        if read is None:
            return None
        code, ignored = read
        if ignored or _declarations_are_inert(code):
            return False
        return None

    def hazards(self) -> list[Hazard]:
        return [
            Hazard(
                id="dart_test.no_tests_ran",
                summary="a path or name filter matching nothing runs no test",
                detail=(
                    "`dart test` and `flutter test` print 'No tests ran.' and "
                    "exit 79 when a selector or --name matches nothing; across "
                    "several packages one such run hides inside a green total."
                ),
                detect=r"(?m)^No tests ran\.",
            ),
        ]

    def lint_findings(
        self, stdout: str, stderr: str, root: Path
    ) -> list[LintFinding] | None:
        """``dart analyze``'s and ``flutter analyze``'s findings, either
        format whichever runner this is (ADR-041 D5, ``adapters/dart_lint``);
        both print them on the standard output."""
        return analyzer_findings(stdout, root)

    def read_run(self, stdout: str, stderr: str, code: int, bundle=None) -> TestResult:
        """The console is the only record a Dart run writes.

        The {result_bundle} directory holds the lcov report the coverage
        command wrote there, not test counts. Handing it to the base reader
        would note "a result bundle was written but could not be read" on
        every coverage run, which is false.
        """
        return self.parse_test_output(stdout, stderr, code)

    def parse_test_output(self, stdout: str, stderr: str, code: int) -> TestResult:
        """The reporter's closing line, `+P ~S -F: <verdict>`, per run.

        `+` counts passed tests, `~` skipped, `-` failed. One line closes each
        run, so output holding several runs (a script testing every package
        of a workspace) is summed over those lines. A progress line carries
        the same counts but is not read, because it is not a total. Executed
        tests are passed plus failed: a skipped test ran nothing.
        """
        text = _ANSI.sub("", f"{stdout}\n{stderr}").replace("\r", "\n")
        live = [h for h in self.hazards() if h.matches(text)]
        closing = list(_SUMMARY.finditer(text))
        no_tests = _NO_TESTS.search(text) is not None
        total = failed = skipped = None
        note = ""
        if closing:
            passed = sum(int(m.group("passed")) for m in closing)
            failed = sum(int(m.group("failed") or 0) for m in closing)
            skipped = sum(int(m.group("skipped") or 0) for m in closing)
            total = passed + failed
        elif no_tests:
            total = 0
        else:
            note = "no dart test summary line found in the output"
        if no_tests:
            note = "a run printed 'No tests ran.': its selector or name filter matched nothing"
        return TestResult(
            passed=code == 0,
            exit_code=code,
            total=total,
            failed=failed,
            failed_tests=failed,
            skipped=skipped,
            hazards=live,
            note=note,
        )

    def parse_coverage(self, raw: str) -> dict[str, float]:
        """Each `.dart` file's line coverage, from lcov records or summary rows.

        lcov is what the Dart toolchain writes (`SF:` ... `LF:` ... `LH:` ...
        `end_of_record`), so a project needs no script of its own to be
        measured: the default report leg prints the file. A record is read
        only when it is complete, names a `.dart` file, and counts at least
        one line with no more lines hit than found. A record with no lines
        found is the reporter saying there was nothing to measure; that is
        not a percentage, and :meth:`carries_executable_code` answers for it.

        A summary row, `<path>  <cells>  <pct>%`, is read the way the python
        adapter reads coverage.py's table: anchored on the `.dart` name at the
        start of a line, then any number of integer cells on the SAME line,
        then the first percentage. That keeps a test's progress line or a
        stack frame, which can name a `.dart` file and a percentage, from
        becoming a measurement, and it keeps the row from reaching onto the
        next line for its numbers.

        A file read twice is kept at its lower figure. Merging two reports is
        the reporter's job, and the higher figure is the one that can pass
        code nobody measured.
        """
        out: dict[str, float] = {}

        def keep(name: str, pct: float) -> None:
            out[name] = min(pct, out.get(name, pct))

        for name, pct in _lcov_records(raw):
            keep(name, pct)
        for match in _COVERAGE_ROW.finditer(raw):
            pct = float(match.group("pct"))
            if pct <= 100:
                keep(match.group("file"), pct)
        return out


class FlutterAdapter(DartAdapter):
    """A package depending on the Flutter SDK: `flutter test`, `flutter analyze`."""

    id = "flutter"

    manifest_defaults: ClassVar[dict[str, Any]] = {
        "commands": {
            "build": None,
            "test": "flutter test",
            "test_one": "flutter test {selector}",
            "lint": "flutter analyze",
            "coverage": "flutter test --coverage --coverage-path={result_bundle}/lcov.info",
            "coverage_one": (
                "flutter test --coverage --coverage-path={result_bundle}/lcov.info {selector}"
            ),
            "coverage_report": "cat {result_bundle}/lcov.info",
        },
        "docs": _DOCS,
    }

    def detect(self, root: Path) -> bool:
        return (root / "pubspec.yaml").is_file() and _uses_flutter(root)

    def hazards(self) -> list[Hazard]:
        """Dart's, and the two read from a resolved command (ADR-041 D6)."""
        return [*super().hazards(), UPDATE_GOLDENS, NO_EXPLICIT_DEVICE]

    def command_hazards(self, command: str, *, device_named: bool = False) -> CommandReading:
        """Whether a run that chooses a device names one (ADR-041 D6,
        ``flutter.no_explicit_device``), read from the command's shell words.

        A command led by ``dart`` runs on the host and chooses no device. One
        led by anything but ``flutter``, or that does not read as shell
        words, is noted "cannot tell" and raises nothing. ``device_named``
        (the run's template carries its target's device) asks nothing.
        """
        if device_named:
            return CommandReading()
        try:
            words = shlex.split(command)
        except ValueError:
            return CommandReading(notes=(CANNOT_TELL,))
        lead = posixpath.basename(words[0]) if words else ""
        if lead == "dart":
            return CommandReading()
        if lead != "flutter":
            return CommandReading(notes=(CANNOT_TELL,))
        if _chooses_a_device(words[1:]):
            return CommandReading(hazards=(NO_EXPLICIT_DEVICE,))
        return CommandReading()


#: What a command no reader can read is noted with (ADR-041 ruling 15).
CANNOT_TELL = "cannot tell whether a device is named"

#: ``flutter test --update-goldens`` (ADR-041 D6 (a)): the token after
#: ``flutter test`` in one simple command, ``flutter`` named by a path too.
UPDATE_GOLDENS = Hazard(
    id="flutter_test.update_goldens",
    summary="a golden test run with --update-goldens passes by rewriting its images",
    detail=(
        "`flutter test --update-goldens` writes each golden it compares against "
        "from the widget it renders, so a test that no longer matches passes, "
        "and nothing in the output says an image was rewritten."
    ),
    command=(
        r"(?:^|(?<=[\s;&|(/]))flutter\s+test\b[^;&|\n]*?(?<=\s)--update-goldens(?![\w-])"
    ),
    can_overstate=True,
)

#: A device run naming no device (ADR-041 D6 (d)): answered from the command's
#: words by :meth:`FlutterAdapter.command_hazards`, so it carries no regex.
#: ``can_overstate`` is left unset, the safe default.
NO_EXPLICIT_DEVICE = Hazard(
    id="flutter.no_explicit_device",
    summary="an integration test, drive or run with no -d picks whatever device is attached",
    detail=(
        "With no -d or --device-id, `flutter test integration_test`, `flutter drive` "
        "and `flutter run` choose a device themselves and the output does not name "
        "it, so the run may describe something other than the target under test."
    ),
)

#: The subcommands that run on a device: ``test`` only for a path under
#: ``integration_test/``.
_DEVICE_SUBCOMMANDS = frozenset({"drive", "run"})
_DEVICE_OPTIONS = ("-d", "--device-id")


def _chooses_a_device(words: Sequence[str]) -> bool:
    """Whether the words after ``flutter`` run on a device naming none."""
    subcommand: str | None = None
    positional: list[str] = []
    named = False
    skip = False
    for word in words:
        if skip:
            skip = False
            continue
        if word in _DEVICE_OPTIONS:
            named = skip = True
        elif word.startswith("--device-id=") or (
            word.startswith("-d") and not word.startswith("--")
        ):
            named = True
        elif word.startswith("-"):
            continue
        elif subcommand is None:
            subcommand = word
        else:
            positional.append(word)
    if named:
        return False
    if subcommand in _DEVICE_SUBCOMMANDS:
        return True
    return subcommand == "test" and any(_integration_path(word) for word in positional)


def _integration_path(word: str) -> bool:
    parts = posixpath.normpath(word).split("/")
    return parts[0] == "integration_test"


#: A dependency on the Flutter SDK, `sdk: flutter`, under any dependency key.
_FLUTTER_SDK = re.compile(
    r"""^[ \t]+sdk:[ \t]*["']?flutter["']?[ \t]*(?:#.*)?$""", re.MULTILINE
)


# -- failing tests, their selectors and a run's scope (ADR-041 D9) ------------

#: The line opening the reporter's closing list of failing tests.
_FAILING_HEADER = re.compile(r"^Failing tests:[ \t]*$", re.MULTILINE)

#: One entry of that list: indented, a ``.dart`` path, ``: ``, the full name.
_FAILING_ENTRY = re.compile(r"[ \t]+(?P<path>\S.*?\.dart): (?P<name>.*)")

#: An identity :meth:`DartAdapter.failing_test_ids` names, cut at its first
#: ``.dart::``, so a name holding ``::`` keeps it.
_IDENTITY = re.compile(r"(?P<path>.+?\.dart)::(?P<name>.*)", re.DOTALL)

#: Each character of Dart's regular-expression syntax. Nothing else is
#: escaped: an escape on a letter or a digit changes what it means (``\d``).
_REGEX_SYNTAX = re.compile(r"[\\^$.*+?()\[\]{}|]")

#: The runners whose ``--name`` a selector is built for.
_DART_RUNNERS = (["dart", "test"], ["flutter", "test"])

_DART_TEST_NARROWING = frozenset(
    {"--name", "-n", "--plain-name", "-N", "--tags", "-t", "--exclude-tags", "-x"}
)
_DART_TEST_KEEPS_WITH_VALUE = frozenset(
    {"--reporter", "-r", "--coverage-path", "--concurrency", "-j"}
)
_DART_TEST_KEEPS_FLAG = frozenset({"--no-pub"})


def _listed(text: str, start: int) -> list[tuple[str, str]] | None:
    """The ``(path, name)`` entries of one list opening at ``start``, read
    while lines are indented; ``None`` for an indented line of another shape."""
    entries: list[tuple[str, str]] = []
    for line in text[start:].lstrip("\n").split("\n"):
        if not line[:1].isspace() or not line.strip():
            break
        match = _FAILING_ENTRY.fullmatch(line)
        if match is None:
            return None
        entries.append((match.group("path"), match.group("name")))
    return entries


def _led_by_a_dart_runner(template: str | None) -> bool:
    """Does the ``test_one`` template's command line open with a runner
    whose ``--name`` the selector is built for?"""
    try:
        words = shlex.split(template or "")
    except ValueError:
        return False
    return words[:2] in _DART_RUNNERS


def _option_name(token: str) -> tuple[str, bool]:
    """An option's name and whether its value is attached to it, after ``=``
    or, for a one-letter option, straight after the letter (``-j4``)."""
    if "=" in token:
        return token.split("=", 1)[0], True
    if len(token) > 2 and token[1] != "-":
        return token[:2], True
    return token, False


def _uses_flutter(root: Path) -> bool:
    try:
        text = (root / "pubspec.yaml").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return _FLUTTER_SDK.search(text) is not None


# -- source areas (ADR-041 D8, DEC_ADR_041_I4) ---------------------------------


def _workspace_packages(root: Path) -> list[Path] | None:
    """The root package and every member of its pub workspace, nested ones
    read through, each once. ``None`` when any ``pubspec.yaml`` read cannot
    be, or an entry of a ``workspace:`` list does not resolve."""
    packages: list[Path] = []
    seen: set[str] = set()
    pending = ["."]
    while pending:
        folder = pending.pop()
        if folder in seen:
            continue
        seen.add(folder)
        members = _workspace_members(root, folder)
        if members is None:
            return None
        packages.append(root / folder)
        pending.extend(members)
    return packages


def _workspace_members(root: Path, folder: str) -> list[str] | None:
    """The project-relative folders a package's ``workspace:`` list names,
    those under a test, tool or dot folder left out. ``[]`` for a package
    that lists none."""
    pubspec = _read_pubspec(root / folder / "pubspec.yaml")
    if pubspec is None:
        return None
    entries = pubspec.get("workspace")
    if entries is None:
        return []
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        return None
    members: list[str] = []
    for entry in entries:
        named = _members_named(root, folder, entry)
        if named is None:
            return None
        members.extend(
            member
            for member in named
            if not any(part in _NOT_AREAS or part.startswith(".") for part in member.split("/"))
        )
    return members


def _members_named(root: Path, folder: str, entry: str) -> list[str] | None:
    """The package folders one ``workspace:`` entry names, project-relative.

    A path relative to the listing package; one holding a glob character
    names each folder it matches that holds a ``pubspec.yaml``. ``None`` for
    an entry that is absolute, climbs out of the project, or names no
    package.
    """
    if not entry.strip() or posixpath.isabs(entry):
        return None
    relative = posixpath.normpath(posixpath.join(folder, entry))
    if relative == ".." or relative.startswith("../"):
        return None
    if any(char in entry for char in "*?["):
        return sorted(
            path.relative_to(root).as_posix()
            for path in root.glob(relative)
            if (path / "pubspec.yaml").is_file()
        )
    if not (root / relative / "pubspec.yaml").is_file():
        return None
    return [relative]


def _read_pubspec(path: Path) -> Mapping[str, Any] | None:
    """A ``pubspec.yaml`` as a mapping, or ``None`` when it is not one."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    return data if isinstance(data, Mapping) else None


def _package_areas(package: Path) -> list[Path]:
    """Each subdirectory of the package's ``lib/src/`` holding Dart, else its
    ``lib`` when that holds Dart, else nothing."""
    src = package / "lib" / "src"
    areas = [
        child
        for child in (sorted(src.iterdir()) if src.is_dir() else ())
        if child.is_dir() and not child.name.startswith(".") and _holds_dart(child)
    ]
    if areas:
        return areas
    lib = package / "lib"
    return [lib] if lib.is_dir() and _holds_dart(lib) else []


def _holds_dart(folder: Path) -> bool:
    return any(path.is_file() for path in folder.rglob("*.dart"))


#: Terminal colour codes, which a reporter writing to a terminal emits.
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

#: The line closing one run of the `package:test` reporter.
_SUMMARY = re.compile(
    r"^(?:[\d:]+ )?\+(?P<passed>\d+)(?: ~(?P<skipped>\d+))?(?: -(?P<failed>\d+))?: "
    r"(?:All tests passed!|Some tests failed\.|All tests skipped\.)",
    re.MULTILINE,
)

_NO_TESTS = re.compile(r"^No tests ran\.", re.MULTILINE)

#: A summary row: the name, integer cells on the same line, the percentage.
_COVERAGE_ROW = re.compile(
    r"^[ \t]*(?P<file>[\w./+-]+\.dart)(?:[ \t]+\d+)*[ \t]+(?P<pct>\d+(?:\.\d+)?)%",
    re.MULTILINE,
)


def _lcov_records(raw: str) -> list[tuple[str, float]]:
    """``(file, percent)`` for every complete, consistent `.dart` lcov record."""
    found: list[tuple[str, float]] = []
    name: str | None = None
    counts: dict[str, int | None] = {}
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("SF:"):
            name, counts = line[3:].strip(), {}
        elif line[:3] in ("LF:", "LH:") and name is not None:
            counts[line[:2]] = _count(line[3:])
        elif line == "end_of_record" and name is not None:
            lines, hit = counts.get("LF"), counts.get("LH")
            if name.endswith(".dart") and lines and hit is not None and hit <= lines:
                found.append((name, 100.0 * hit / lines))
            name = None
    return found


def _count(value: str) -> int | None:
    value = value.strip()
    return int(value) if value.isdigit() else None


# -- the region reader (ADR-041 D8, DEC_ADR_041_I4) ---------------------------
#
# One reader of Dart's comments and strings, as `_swift_regions` is Swift's.
# The lexical mask, the executable text and the declaration reader below all
# consume it, so they cannot disagree about where a comment or a string is.

#: How deep ``${}`` interpolations may nest (ADR-041 D8, ruled design
#: reading): a string inside this many is read, one more is "not finished",
#: so a pathological file costs bounded work and bounded recursion.
_MAX_INTERPOLATION_DEPTH = 16

#: Where plain code stops: a comment, a quote, or a brace, which matters only
#: inside an interpolation.
_CODE_STOP = re.compile(r"/[/*]|['\"{}]")


def _string_stop(quote: str, raw: bool) -> re.Pattern[str]:
    """What ends a run of string text: its closing quote, an escape or an
    interpolation where the string is not raw, a newline where it is one-line."""
    parts = [re.escape(quote)]
    if not raw:
        parts += [r"\\", r"\$\{"]
    if len(quote) == 1:
        parts.append("\n")
    return re.compile("|".join(parts))


_STRING_STOP = {
    (quote * size, raw): _string_stop(quote * size, raw)
    for quote in "'\""
    for size in (1, 3)
    for raw in (False, True)
}

Region = tuple[str, int, int]


def _dart_regions(text: str) -> tuple[list[Region], bool]:
    """``text`` cut into code, comment and string regions, and whether it ended.

    The regions are ``(kind, start, end)`` offsets that cover the text, the
    kinds those of :data:`~invariant.adapters.base.LEXICAL_REGIONS`. Adjacent
    code, and adjacent strings, are one region; each comment is its own.

    A ``//`` inside a string and a quote inside a comment each break the naive
    reading of the other, so both are read in one left-to-right pass:
    whichever opens first wins. Block comments nest, as Dart's do. A string is
    single-, double- or triple-quoted, raw (an ``r`` before the quote that
    does not end an identifier) or not. In a string that is not raw a
    backslash takes the next character, ``$name`` is part of the string, and
    ``${ ... }`` is code, its delimiters included, read as the top level is
    (comments, strings and braces) up to the ``}`` that balances it.

    The second value is ``False`` for an unclosed comment or string, a newline
    in a one-line string, an interpolation whose braces never balance, and
    interpolation nested deeper than :data:`_MAX_INTERPOLATION_DEPTH`. The
    text is still covered: what follows is read as the kind open where the
    reader stopped.
    """
    regions: list[Region] = []
    finished = _read_code(text, 0, 0, regions) >= 0
    return regions, finished


def _emit(regions: list[Region], kind: str, start: int, end: int) -> None:
    """Append a region, joining it to a code or string region it continues."""
    if start >= end:
        return
    if regions and kind != "comments" and regions[-1][0] == kind and regions[-1][2] == start:
        regions[-1] = (kind, regions[-1][1], end)
    else:
        regions.append((kind, start, end))


def _read_code(text: str, i: int, depth: int, regions: list[Region]) -> int:
    """Code from ``i``, its comments and strings emitted as their own regions.

    At ``depth`` 0 it reads to the end and answers ``len(text)``. Inside an
    interpolation it reads to the ``}`` that closes it and answers that
    brace's offset, unemitted. ``-1``: something it opened never closed.
    """
    start, braces, n = i, 0, len(text)
    while True:
        match = _CODE_STOP.search(text, i)
        if match is None:
            _emit(regions, "code", start, n)
            return n if depth == 0 else -1
        at, token = match.start(), match.group()
        if token in "{}":
            i = at + 1
            if depth and token == "{":
                braces += 1
            elif depth and braces == 0:
                _emit(regions, "code", start, at)
                return at
            elif depth:
                braces -= 1
            continue
        opening = at - 1 if token in "'\"" and _raw_prefix(text, at, start) else at
        _emit(regions, "code", start, opening)
        if token == "//":
            newline = text.find("\n", at)
            end = n if newline < 0 else newline
            _emit(regions, "comments", at, end)
        elif token == "/*":
            end = _block_comment_end(text, at)
            _emit(regions, "comments", at, n if end < 0 else end)
        else:
            end = _read_string(text, opening, depth, regions)
        if end < 0:
            return -1
        start = i = end


def _raw_prefix(text: str, quote: int, code_from: int) -> bool:
    """Is the character before the quote at ``quote`` a raw string's ``r``?

    Only where it is code and does not end an identifier: ``bar'x'`` is not a
    raw string.
    """
    r = quote - 1
    if r < code_from or text[r] != "r":
        return False
    return r == 0 or not (text[r - 1].isalnum() or text[r - 1] in "_$")


def _read_string(text: str, i: int, depth: int, regions: list[Region]) -> int:
    """A string literal opening at ``i`` (its ``r`` or its quote), its
    interpolations read as code. Past its closing quote, or ``-1``."""
    start, n = i, len(text)
    raw = text[i] == "r"
    quote_at = i + raw
    char = text[quote_at]
    quote = char * 3 if text.startswith(char * 3, quote_at) else char
    stop = _STRING_STOP[(quote, raw)]
    i = quote_at + len(quote)
    while (match := stop.search(text, i)) is not None:
        at, token = match.start(), match.group()
        if token == quote:
            _emit(regions, "strings", start, at + len(quote))
            return at + len(quote)
        if token == "\\":
            i = at + 2
            continue
        if token == "\n" or depth >= _MAX_INTERPOLATION_DEPTH:
            break
        _emit(regions, "strings", start, at)
        _emit(regions, "code", at, at + 2)
        close = _read_code(text, at + 2, depth + 1, regions)
        if close < 0:
            return -1
        _emit(regions, "code", close, close + 1)
        start = i = close + 1
    _emit(regions, "strings", start, n)
    return -1


def _block_comment_end(text: str, i: int) -> int:
    """Past a block comment opening at ``i``; Dart's nest. ``-1``: unclosed."""
    depth = 0
    while i < len(text):
        two = text[i : i + 2]
        if two == "/*":
            depth += 1
            i += 2
        elif two == "*/":
            depth -= 1
            i += 2
            if depth == 0:
                return i
        else:
            i += 1
    return -1


def _dart_executable_text(source: str) -> str | None:
    """``source`` with comments and layout removed and every string kept.

    Each comment becomes a separator, the whitespace of the code between
    strings is collapsed, and each string is kept verbatim, its spacing
    included: a literal is something a coverage run can see change, and
    reducing too little is the safe direction (ADR-012 DN-10). The pieces are
    joined by single spaces. ``None`` for text the reader cannot finish, whose
    reduction would be missing text and compare equal too easily.
    """
    regions, finished = _dart_regions(source)
    if not finished:
        return None
    pieces: list[str] = []
    code: list[str] = []

    def flush() -> None:
        run = " ".join("".join(code).split())
        if run:
            pieces.append(run)
        code.clear()

    for kind, start, end in regions:
        if kind == "strings":
            flush()
            pieces.append(source[start:end])
        else:
            code.append(source[start:end] if kind == "code" else " ")
    flush()
    return " ".join(pieces)


# -- "does this file have anything to measure" -------------------------
#
# Only asked to explain an ABSENT row, so a mistake toward "inert" passes
# unmeasured code. The reader therefore claims inert only for shapes it has
# fully understood, and any doubt (an unfinished comment or string, a brace
# it cannot pair, a member it does not recognise) is "cannot tell". An
# interpolation leaves its `${` and `}` in the reduced text, a brace no inert
# shape holds, so a file holding one is never claimed inert.

#: `// coverage:ignore-file`, as `package:coverage` honours it.
_IGNORE_FILE = re.compile(r"^//\s*coverage:ignore-file\b")

#: build_runner's header, which a generated file opens with (ADR-041 ruling 11).
_GENERATED = "GENERATED CODE - DO NOT MODIFY BY HAND"


def _dart_code(text: str) -> tuple[str, bool] | None:
    """The text with comments removed and every string reduced to `''`.

    Read through :func:`_dart_regions`. Returns the reduced text and whether a
    line comment says `coverage:ignore-file`, or ``None`` where the reader
    cannot finish.
    """
    regions, finished = _dart_regions(text)
    if not finished:
        return None
    out: list[str] = []
    ignored = False
    for kind, start, end in regions:
        chunk = text[start:end]
        if kind == "code":
            out.append(chunk)
        elif kind == "strings":
            out.append("''")
        else:
            ignored = ignored or _IGNORE_FILE.match(chunk) is not None
            out.append(" ")
    return "".join(out), ignored


def _declarations_are_inert(code: str) -> bool:
    """Is every top-level declaration one that compiles to no hittable line?"""
    i, n = 0, len(code)
    while i < n:
        if code[i].isspace():
            i += 1
            continue
        stop = _next_of(code, i, ";{}")
        if stop < 0 or code[stop] == "}":
            return False
        head = _without_annotations(code[i:stop].strip())
        if head is None:
            return False
        if code[stop] == ";":
            if not _inert_statement(head):
                return False
            i = stop + 1
            continue
        close = code.find("}", stop)
        if close < 0 or "{" in code[stop + 1 : close]:
            return False
        if not _inert_block(head, code[stop + 1 : close]):
            return False
        i = close + 1
    return True


def _next_of(code: str, start: int, chars: str) -> int:
    for index in range(start, len(code)):
        if code[index] in chars:
            return index
    return -1


_ANNOTATION = re.compile(r"^@[\w.]+\s*")


def _without_annotations(text: str) -> str | None:
    """``text`` past its leading annotations; ``None`` if one takes arguments."""
    while text.startswith("@"):
        match = _ANNOTATION.match(text)
        if match is None or text[match.end() :].startswith("("):
            return None
        text = text[match.end() :]
    return text


_DIRECTIVE = re.compile(
    r"^(?:library(?:\s+[\w.]+)?|(?:import|export|part)\s*''.*|part\s+of\s+(?:''|[\w.]+))$",
    re.DOTALL,
)


def _inert_statement(text: str) -> bool:
    """A directive, or a typedef (which never holds a function body)."""
    if _DIRECTIVE.match(text):
        return True
    return text.startswith("typedef") and text[7:8].isspace() and "=>" not in text


_CLASS_HEAD = re.compile(
    r"^(?:(?:abstract|base|interface|final|sealed|mixin)\s+)*(?:class|mixin)\s+(?P<name>\w+)"
    r"(?P<rest>[^(=]*)$",
    re.DOTALL,
)
_ENUM = re.compile(r"^enum\s+\w+$")
_ENUM_VALUES = re.compile(r"^\s*(?:\w+\s*(?:,\s*\w+\s*)*,?)?\s*$")


def _inert_block(head: str, body: str) -> bool:
    """A plain enum, or a class or mixin of abstract member signatures."""
    if _ENUM.match(head):
        return _ENUM_VALUES.match(body) is not None
    match = _CLASS_HEAD.match(head)
    if match is None:
        return False
    members = body.split(";")
    if members[-1].strip():
        return False
    return all(_abstract_member(m.strip(), match.group("name")) for m in members[:-1])


_NOT_ABSTRACT = re.compile(
    r"^(?:static|factory|const|external|late|var|final|covariant)\b"
)
_GETTER = re.compile(r"\bget\s+\w+$")


def _abstract_member(text: str, owner: str) -> bool:
    """A member signature with no body, initialiser or constructor."""
    member = _without_annotations(text)
    if not member or "=" in member or _NOT_ABSTRACT.match(member):
        return False
    if re.match(rf"^{re.escape(owner)}\s*[.(]", member):
        return False
    if member.startswith("abstract") and member[8:9].isspace():
        return True
    if "(" in member:
        return member.endswith(")")
    return _GETTER.search(member) is not None
