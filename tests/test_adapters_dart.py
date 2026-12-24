"""The dart and flutter adapters (ADR-019).

The console and lcov samples below are verbatim from `dart test` (Dart SDK
3.13) run on a throwaway package, so the parser is held to what the tool
prints rather than to what its documentation says it prints.
"""

from pathlib import Path

import pytest
from test_domains import git_project

from invariant.adapters import available, defaults_for, detect, get_adapter
from invariant.adapters.dart import _MAX_INTERPOLATION_DEPTH, _dart_regions
from invariant.core.errors import UsageError
from invariant.domains.pipeline import PipelineDomain, _refuse_chained_coverage
from invariant.domains.session import SessionDomain

DART = get_adapter("dart")
FLUTTER = get_adapter("flutter")

#: `dart test` over two files: one pass, one failure, one skip.
RED_RUN = """\
00:00 +0: loading test/b_test.dart
00:00 +0: test/b_test.dart: ok
00:00 +1: test/a_test.dart: adds
00:00 +2: test/a_test.dart: fails
00:00 +2 -1: test/a_test.dart: fails [E]
  Expected: <4>
    Actual: <3>

  package:matcher        expect
  test/a_test.dart 5:23  main.<fn>

00:00 +2 -1: test/a_test.dart: skipped
  Skip: later
00:00 +2 ~1 -1: Some tests failed.

Failing tests:
  test/a_test.dart: fails
"""

GREEN_RUN = """\
00:00 +0: loading test/b_test.dart
00:00 +0: ok
00:00 +1: All tests passed!
"""

NO_TESTS = """\
00:00 +0: loading test/b_test.dart
No tests ran.
No tests match regular expression "nomatch".
"""

ALL_SKIPPED = """\
00:00 +0: loading test/c_test.dart
00:00 +0: sub
00:00 +0 ~1: All tests skipped.
"""

LCOV = """\
SF:/work/app/packages/core/lib/core.dart
DA:1,2
DA:2,0
DA:3,0
LF:3
LH:1
end_of_record
SF:lib/main.dart
DA:3,1
LF:4
LH:4
end_of_record
"""


class TestRegistry:
    def test_both_ids_are_registered(self):
        assert {"dart", "flutter"} <= set(available())
        assert DART.id == "dart"
        assert FLUTTER.id == "flutter"

    def test_dart_defaults_run_dart_test(self):
        commands = defaults_for("dart")["commands"]
        assert commands["test"] == "dart test"
        assert commands["test_one"] == "dart test {selector}"
        assert commands["lint"] == "dart analyze"
        assert "--coverage-path={result_bundle}/lcov.info" in commands["coverage"]
        assert "{selector}" in commands["coverage_one"]
        assert commands["coverage_report"] == "cat {result_bundle}/lcov.info"

    def test_flutter_defaults_run_flutter_test(self):
        commands = defaults_for("flutter")["commands"]
        assert commands["test"] == "flutter test"
        assert commands["test_one"] == "flutter test {selector}"
        assert commands["lint"] == "flutter analyze"
        assert commands["coverage"].startswith("flutter test --coverage ")
        assert commands["coverage_report"] == "cat {result_bundle}/lcov.info"

    @pytest.mark.parametrize("ecosystem", ["dart", "flutter"])
    def test_the_report_leg_is_not_chained_into_the_run(self, ecosystem):
        commands = defaults_for(ecosystem)["commands"]
        bundle = "/state/coverage/s.coverage.xcresult"
        for key in ("coverage", "coverage_one"):
            run = commands[key].replace("{result_bundle}", bundle)
            report = commands["coverage_report"].replace("{result_bundle}", bundle)
            _refuse_chained_coverage(run, report, bundle)  # does not raise

    def test_default_commands_reads_the_defaults(self):
        assert DART.default_commands()["test"] == "dart test"


class TestDetection:
    def test_a_pure_dart_package(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text("name: pkg\n", encoding="utf-8")
        assert detect(tmp_path) == ["dart"]

    def test_a_flutter_app(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text(
            "name: app\ndependencies:\n  flutter:\n    sdk: flutter\n", encoding="utf-8"
        )
        assert detect(tmp_path) == ["flutter"]

    def test_a_flutter_sdk_dev_dependency_is_flutter(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text(
            "name: pkg\ndev_dependencies:\n  flutter_test:\n    sdk: flutter # tests\n",
            encoding="utf-8",
        )
        assert FLUTTER.detect(tmp_path)
        assert not DART.detect(tmp_path)

    def test_the_word_flutter_elsewhere_is_not_the_sdk(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text(
            "name: pkg\ndescription: not a flutter app; sdk: flutter is absent\n",
            encoding="utf-8",
        )
        assert detect(tmp_path) == ["dart"]

    def test_no_pubspec_is_neither(self, tmp_path):
        assert not DART.detect(tmp_path)
        assert not FLUTTER.detect(tmp_path)

    def test_an_unreadable_pubspec_is_not_flutter(self, tmp_path):
        (tmp_path / "pubspec.yaml").mkdir()
        assert not FLUTTER.detect(tmp_path)
        assert not DART.detect(tmp_path)

    def test_an_undecodable_pubspec_is_not_flutter(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_bytes(b"name: \xff\xfe\n")
        assert not FLUTTER.detect(tmp_path)
        assert DART.detect(tmp_path)

    def test_alongside_another_ecosystem(self, tmp_path):
        (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
        (tmp_path / "pubspec.yaml").write_text("name: pkg\n", encoding="utf-8")
        assert detect(tmp_path) == ["python", "dart"]


class TestClassification:
    def test_source_files_are_dart_files(self):
        changed = [
            Path("lib/a.dart"),
            Path("lib/a.g.dart"),
            Path("README.md"),
            Path("a.py"),
        ]
        assert DART.source_files(changed) == [Path("lib/a.dart"), Path("lib/a.g.dart")]

    @pytest.mark.parametrize(
        "path",
        [
            "test/widget_test.dart",
            "test/helpers/fakes.dart",
            "packages/core/test/core_test.dart",
            "packages/core/test/support/builders.dart",
            "integration_test/app_test.dart",
            "test_driver/integration_test.dart",
            "tool/smoke_test.dart",
        ],
    )
    def test_test_files(self, path):
        assert DART.is_test_file(Path(path)) is True

    @pytest.mark.parametrize(
        "path",
        [
            "lib/main.dart",
            "lib/src/latest.dart",
            "lib/src/contest.dart",
            "lib/src/test/fixtures.dart",
            "lib/src/testing_test.dart",
            "packages/core/lib/test/thing.dart",
            "bin/main.dart",
        ],
    )
    def test_production_files(self, path):
        assert DART.is_test_file(Path(path)) is False

    def test_another_language_is_not_answered(self):
        assert DART.is_test_file(Path("test/test_app.py")) is None

    def test_owns_a_test_file_selector(self):
        assert DART.owns_selector("packages/core/test/core_test.dart")
        assert not DART.owns_selector("packages/core")
        assert not DART.owns_selector("lib/main.dart")

    def test_several_selectors_are_positional(self):
        assert DART.join_selectors(["test/a_test.dart", "test/b_test.dart"]) == (
            "test/a_test.dart test/b_test.dart"
        )


class TestCoverageRows:
    """The `<path>  <hit> <found>  <pct>%` table a summarising script prints."""

    def test_the_script_rows(self):
        raw = (
            "== tests with coverage: packages/dang_core\n"
            "00:01 +1: All tests passed!\n"
            "packages/dang_core/lib/dang_core.dart  1 1  100.0%\n"
            "lib/main.dart  17 19  89.5%\n"
        )
        assert DART.parse_coverage(raw) == {
            "packages/dang_core/lib/dang_core.dart": 100.0,
            "lib/main.dart": 89.5,
        }

    def test_a_row_with_no_count_cells(self):
        assert DART.parse_coverage("lib/a.dart 75%\n") == {"lib/a.dart": 75.0}

    def test_only_dart_rows(self):
        raw = "lib/a.py  1 2  50.0%\nTOTAL  3 4  75.0%\napp.dart.bak  1 1  100%\n"
        assert DART.parse_coverage(raw) == {}

    def test_a_progress_line_is_not_a_measurement(self):
        raw = (
            "00:00 +1: test/a_test.dart: grows 50%\n"
            "  test/a_test.dart 5:23  main.<fn>\n"
            "test/a_test.dart: reaches 90%\n"
        )
        assert DART.parse_coverage(raw) == {}

    def test_a_row_over_a_hundred_percent_is_refused(self):
        assert DART.parse_coverage("lib/a.dart  3 2  150.0%\n") == {}

    def test_a_row_does_not_reach_across_lines(self):
        assert DART.parse_coverage("lib/a.dart\n12 50.0%\n") == {}


class TestCoverageLcov:
    """Dart's own report, `SF:` / `LF:` / `LH:` / `end_of_record`."""

    def test_records_become_line_percentages(self):
        measured = DART.parse_coverage(LCOV)
        assert measured == {
            "/work/app/packages/core/lib/core.dart": pytest.approx(100 / 3),
            "lib/main.dart": 100.0,
        }

    def test_a_record_with_no_lines_found_is_not_a_measurement(self):
        raw = "SF:lib/a.dart\nLF:0\nLH:0\nend_of_record\n"
        assert DART.parse_coverage(raw) == {}

    def test_a_record_missing_a_count_is_not_a_measurement(self):
        assert DART.parse_coverage("SF:lib/a.dart\nLF:4\nend_of_record\n") == {}
        assert DART.parse_coverage("SF:lib/a.dart\nLH:4\nend_of_record\n") == {}

    def test_more_lines_hit_than_found_is_refused(self):
        raw = "SF:lib/a.dart\nLF:2\nLH:3\nend_of_record\n"
        assert DART.parse_coverage(raw) == {}

    def test_a_record_cut_off_before_its_end_is_not_read(self):
        assert DART.parse_coverage("SF:lib/a.dart\nLF:2\nLH:2\n") == {}

    def test_a_non_dart_source_is_not_read(self):
        raw = "SF:lib/a.js\nLF:2\nLH:2\nend_of_record\n"
        assert DART.parse_coverage(raw) == {}

    def test_a_malformed_count_is_not_read(self):
        raw = "SF:lib/a.dart\nLF:two\nLH:2\nend_of_record\n"
        assert DART.parse_coverage(raw) == {}

    def test_counts_do_not_leak_into_the_next_record(self):
        raw = "SF:lib/a.dart\nLF:2\nLH:2\nend_of_record\nSF:lib/b.dart\nend_of_record\n"
        assert DART.parse_coverage(raw) == {"lib/a.dart": 100.0}

    def test_a_file_reported_twice_reads_at_its_lower_figure(self):
        raw = (
            "SF:lib/a.dart\nLF:4\nLH:4\nend_of_record\n"
            "SF:lib/a.dart\nLF:4\nLH:1\nend_of_record\n"
            "lib/a.dart  2 4  50.0%\n"
        )
        assert DART.parse_coverage(raw) == {"lib/a.dart": 25.0}

    def test_crlf_lcov_reads(self):
        raw = "SF:lib/a.dart\r\nLF:2\r\nLH:1\r\nend_of_record\r\n"
        assert DART.parse_coverage(raw) == {"lib/a.dart": 50.0}


class TestTestOutput:
    def test_a_red_run(self):
        result = DART.parse_test_output(RED_RUN, "", 1)
        assert not result.passed
        assert result.total == 3
        assert result.failed == 1
        assert result.failed_tests == 1
        assert result.skipped == 1
        assert result.note == ""

    def test_a_green_run(self):
        result = DART.parse_test_output(GREEN_RUN, "", 0)
        assert result.passed and result.trustworthy
        assert (result.total, result.failed, result.skipped) == (1, 0, 0)

    def test_several_packages_are_summed(self):
        result = DART.parse_test_output(GREEN_RUN + RED_RUN, "", 1)
        assert result.total == 4
        assert result.failed == 1

    def test_no_tests_ran(self):
        result = DART.parse_test_output(NO_TESTS, "", 79)
        assert result.total == 0
        assert "matched nothing" in result.note
        assert [h.id for h in result.hazards] == ["dart_test.no_tests_ran"]
        assert not result.trustworthy

    def test_every_test_skipped_executed_nothing(self):
        result = DART.parse_test_output(ALL_SKIPPED, "", 0)
        assert result.total == 0
        assert result.skipped == 1
        assert not result.trustworthy

    def test_terminal_overwrites_and_colour_are_read_through(self):
        text = "\x1b[32m00:00 +0: x\r00:01 +5\x1b[0m: All tests passed!\n"
        assert DART.parse_test_output(text, "", 0).total == 5

    def test_no_summary_line_is_not_a_count(self):
        result = DART.parse_test_output("Compilation failed", "", 1)
        assert result.total is None
        assert result.note == "no dart test summary line found in the output"

    def test_the_summary_on_stderr_is_read(self):
        assert DART.parse_test_output("", GREEN_RUN, 0).total == 1

    def test_a_bundle_directory_is_not_a_result_bundle(self, tmp_path):
        """The bundle holds the lcov file only; it carries no test counts."""
        (tmp_path / "lcov.info").write_text("SF:lib/a.dart\n", encoding="utf-8")
        result = DART.read_run(GREEN_RUN, "", 0, bundle=tmp_path)
        assert result.total == 1
        assert result.source == "console"
        assert "result bundle" not in result.note


class TestExecutableCode:
    """Explains an ABSENT row: `dart test` writes no lcov record for these."""

    def write(self, tmp_path, text, name="a.dart"):
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    @pytest.mark.parametrize(
        "text",
        [
            "library;\n",
            "// A barrel.\nexport 'src/a.dart';\nexport 'src/b.dart' show B, C;\n",
            "/* outer /* nested */ still */\nimport 'dart:io' as io;\npart 'a.g.dart';\n",
            "part of 'parent.dart';\n",
            "import 'a.dart' if (dart.library.io) 'b.dart';\n",
            r"export r'raw\path.dart';" + "\n",
            "export '''triple.dart''';\n",
            "export 'it\\'s.dart';\n",
            "@JS\nlibrary;\n",
            (
                "/// Doc.\nabstract interface class Port {\n  int get x;\n  void f(int a);\n"
                "  abstract final int y;\n  @override\n  String toString();\n}\n"
            ),
            "sealed class Shape {}\nfinal class Sq extends Shape {}\n",
            "mixin class M implements Comparable<M> {\n  set v(int value);\n}\n",
            "enum Colour { red, green, }\n",
            "typedef Cb = void Function(int);\n",
            "// coverage:ignore-file\nint mul(int a, int b) => a * b;\n",
            "//coverage:ignore-file\nclass Generated { void go() { print(1); } }\n",
            "",
        ],
    )
    def test_inert(self, tmp_path, text):
        assert DART.carries_executable_code(self.write(tmp_path, text)) is False

    @pytest.mark.parametrize(
        "text",
        [
            "int add(int a, int b) => a + b;\n",
            "void main() {}\n",
            "final x = 1;\n",
            "abstract class W {\n  const W();\n  void f();\n}\n",
            "abstract class W {\n  W.named();\n}\n",
            "abstract class W {\n  factory W() => _W();\n}\n",
            "abstract class W {\n  static int n();\n}\n",
            "abstract class W {\n  void f({int a = 1});\n}\n",
            "abstract class W {\n  void f() {}\n}\n",
            "abstract class W {\n  int x;\n}\n",
            "abstract class W {\n  @Deprecated('no')\n  void f();\n}\n",
            "class W {\n  int x;\n}\n",
            "extension E on int {\n  int get twice => this * 2;\n}\n",
            "enum E { a(1); const E(this.v); final int v; }\n",
            "export 'a.dart'\n",
            "import 'a.dart'; void main() {}\n",
            "import 'a.dart' // trailing\n;\nint f() => 1;\n",
            "class W {\n",
            "class W }\n",
            "export 'unterminated.dart;\n",
            "export \"${'interp'}.dart\";\n",
            "/* never closed\nexport 'a.dart';\n",
            "export 'a.dart'; // coverage:ignore-line\nint f() => 1;\n",
            "const s = '// coverage:ignore-file';\nint f() => 1;\n",
            "class W {}\nint f() => 1;\n",
            "abstract class W {\n  void f()\n}\n",
            "@JS('x')\nlibrary;\n",
            "export '''never closed.dart\n",
        ],
    )
    def test_not_claimed_inert(self, tmp_path, text):
        assert DART.carries_executable_code(self.write(tmp_path, text)) is None

    def test_another_language_is_not_answered(self, tmp_path):
        assert (
            DART.carries_executable_code(self.write(tmp_path, "x = 1\n", "a.py"))
            is None
        )

    def test_an_unreadable_file_is_not_answered(self, tmp_path):
        assert DART.carries_executable_code(tmp_path / "missing.dart") is None
        path = tmp_path / "bin.dart"
        path.write_bytes(b"\xff\xfe\x00")
        assert DART.carries_executable_code(path) is None


def test_the_family_shares_its_output_hazards():
    """Flutter adds the two read from a command (ADR-041 D6); a pure Dart
    project has no flutter_test and no device."""
    dart = [h.id for h in DART.hazards()]
    flutter = [h.id for h in FLUTTER.hazards()]
    assert flutter[: len(dart)] == dart
    assert flutter[len(dart):] == ["flutter_test.update_goldens", "flutter.no_explicit_device"]


class TestThroughThePipeline:
    """The default report leg reads the lcov file the run wrote into its bundle."""

    #: Stands in for `dart test --coverage-path=<bundle>/lcov.info`: prints the
    #: reporter's closing line, and writes lcov only when told to.
    FAKE_DART = """\
echo "00:00 +2: All tests passed!"
if [ "$2" = write ]; then
  mkdir -p "$1"
  printf 'SF:%s/lib/a.dart\\nLF:4\\nLH:3\\nend_of_record\\n' "$PWD" > "$1/lcov.info"
fi
"""

    def project(self, tmp_path, mode):
        root = tmp_path / "proj"
        manifest = git_project(
            root,
            {
                "version": 1,
                "project": {"name": "demo", "ecosystems": ["dart"]},
                "commands": {"coverage": f"sh fake-dart.sh {{result_bundle}} {mode}"},
            },
        )
        (root / "fake-dart.sh").write_text(self.FAKE_DART, encoding="utf-8")
        session = SessionDomain(manifest).start("x")
        pipelines = PipelineDomain(manifest)
        pipelines.start(session.id, task="t")
        return pipelines, session, root

    def test_the_lcov_report_becomes_the_measurement(self, tmp_path):
        pipelines, session, root = self.project(tmp_path, "write")
        result = pipelines.run_coverage(session.id, cwd=root)
        assert result["report_command"].startswith("cat ")
        assert result["coverage"] == {f"{root}/lib/a.dart": 75.0}
        run = pipelines.current(session.id).evidence["coverage_runs"]["dart"]["run"]
        assert (run["executed"], run["failed"], run["suite_passed"]) == (2, 0, True)

    def test_a_run_that_wrote_no_report_is_not_given_the_last_one(self, tmp_path):
        pipelines, session, root = self.project(tmp_path, "write")
        pipelines.run_coverage(session.id, cwd=root)
        (root / "fake-dart.sh").write_text(
            self.FAKE_DART.replace("= write ]", "= never ]"), encoding="utf-8"
        )
        with pytest.raises(UsageError, match="no per-file measurements"):
            pipelines.run_coverage(session.id, cwd=root)


# -- the region reader (ADR-041 D8, DEC_ADR_041_I4) ------------------------------


def read(text):
    """The reader's regions as ``(kind, text)`` pairs, and whether it finished."""
    regions, finished = _dart_regions(text)
    assert "".join(text[start:end] for _, start, end in regions) == text
    assert all(start < end for _, start, end in regions)
    return [(kind, text[start:end]) for kind, start, end in regions], finished


def nested(depth):
    """A string inside ``depth`` nested ``${}`` interpolations."""
    text = "'x'"
    for _ in range(depth):
        text = "'${" + text + "}'"
    return text


class TestRegions:
    """One left-to-right pass: whichever opens first, a comment or a string, wins."""

    def test_comments_nest_and_doc_comments_are_comments(self):
        text = "a /* x /* y */ z */ b // tail\n/// doc\n/** d */c"
        assert read(text) == (
            [
                ("code", "a "),
                ("comments", "/* x /* y */ z */"),
                ("code", " b "),
                ("comments", "// tail"),
                ("code", "\n"),
                ("comments", "/// doc"),
                ("code", "\n"),
                ("comments", "/** d */"),
                ("code", "c"),
            ],
            True,
        )

    def test_a_comment_inside_a_string_is_the_string(self):
        assert read("u = 'http://a'; // c") == (
            [("code", "u = "), ("strings", "'http://a'"), ("code", "; "), ("comments", "// c")],
            True,
        )

    def test_a_quote_inside_a_comment_is_the_comment(self):
        assert read("// it's\nx")[0] == [("comments", "// it's"), ("code", "\nx")]

    @pytest.mark.parametrize(
        "literal",
        [
            "'a'", '"a"', "'''a\n'' b'''", '"""a\n"" b"""',
            r"r'a\'", r'r"a\"', "r'''a ${b} \\'''", 'r"""a\n${b}"""',
            r"'it\'s'", r"'\${not}'", "'a $b c'",
        ],
    )
    def test_each_string_form_is_read_whole(self, literal):
        assert read(f"x = {literal};") == (
            [("code", "x = "), ("strings", literal), ("code", ";")],
            True,
        )

    def test_a_raw_string_neither_escapes_nor_interpolates(self):
        assert read(r"r'\${a}' + b") == ([("strings", r"r'\${a}'"), ("code", " + b")], True)

    def test_an_r_ending_an_identifier_is_not_a_raw_prefix(self):
        """`ar'\\''` read raw would close at the second quote and leave one open."""
        assert read(r"ar'\''") == ([("code", "ar"), ("strings", r"'\''")], True)

    def test_a_simple_interpolation_is_part_of_its_string(self):
        assert read("'a $b c'") == ([("strings", "'a $b c'")], True)

    def test_the_nested_interpolation_the_analyzer_accepts(self):
        """IDEA_047's trap, run through the analyzer in ADR-041's record."""
        assert read("""'a ${"b ${'c'}"} d'""") == (
            [
                ("strings", "'a "),
                ("code", "${"),
                ("strings", '"b '),
                ("code", "${"),
                ("strings", "'c'"),
                ("code", "}"),
                ("strings", '"'),
                ("code", "}"),
                ("strings", " d'"),
            ],
            True,
        )

    @pytest.mark.parametrize(
        ("text", "code"),
        [
            ("'${ {1: 2}[1] }'", "${ {1: 2}[1] }"),
            ("'${() { return 1; }()}'", "${() { return 1; }()}"),
        ],
    )
    def test_braces_inside_an_interpolation_pair_before_it_closes(self, text, code):
        assert read(text) == ([("strings", "'"), ("code", code), ("strings", "'")], True)

    def test_a_comment_inside_an_interpolation_is_read_as_one(self):
        assert read("'${a /* } */ }'") == (
            [
                ("strings", "'"),
                ("code", "${a "),
                ("comments", "/* } */"),
                ("code", " }"),
                ("strings", "'"),
            ],
            True,
        )

    @pytest.mark.parametrize(
        "text",
        [
            "/* never closed",
            "/* a /* b */ still open",
            "'never closed",
            "'a\nb'",
            "'''never closed\n",
            "r'''never closed",
            "'${ {a }'",
            "'${a'",
            "'${ a ",
            "'tail \\",
        ],
    )
    def test_what_it_cannot_finish_is_unfinished_and_still_covered(self, text):
        assert read(text)[1] is False

    def test_nesting_is_read_to_its_bound_and_no_further(self):
        assert read(nested(_MAX_INTERPOLATION_DEPTH))[1] is True
        assert read(nested(_MAX_INTERPOLATION_DEPTH + 1))[1] is False

    def test_empty_text_is_finished(self):
        assert read("") == ([], True)


DART_SOURCE = (
    "// Colour(0x1) in a comment\n"
    "final a = 'Colour(0x2) // not a comment';\n"
    "final b = Colour(0x3); /* block\n   still */\n"
    "final c = 'x ${Colour(0x4)} y';\n"
)


def same_shape(a, b):
    return [len(line) for line in a.split("\n")] == [len(line) for line in b.split("\n")]


class TestMask:
    LIB = Path("lib/src/view.dart")

    @pytest.mark.parametrize("adapter", [DART, FLUTTER])
    def test_both_offer_mask_imports_and_markers(self, adapter):
        """``markers`` joined with its engine in increment 6 (DEC_ADR_041_I6)."""
        assert adapter.guideline_engines == frozenset({"mask", "imports", "markers"})

    def mask(self, keep, text=DART_SOURCE, path=LIB):
        return DART.lexical_mask(path, text, keep)

    def test_code_keeps_code_and_interpolations_in_place(self):
        out = self.mask("code")
        assert same_shape(out, DART_SOURCE)
        lines = out.split("\n")
        assert lines[0].strip() == ""
        literal = "'Colour(0x2) // not a comment'"
        assert lines[1].rstrip() == "final a = " + " " * len(literal) + ";"
        assert lines[2].rstrip() == "final b = Colour(0x3);"
        assert lines[4].split() == ["final", "c", "=", "${Colour(0x4)}", ";"]

    def test_comments_keeps_only_comments(self):
        out = self.mask("comments")
        assert same_shape(out, DART_SOURCE)
        assert out.split("\n")[0] == "// Colour(0x1) in a comment"
        assert "not a comment" not in out and "0x3" not in out and "0x4" not in out
        assert out.split("\n")[2].strip() == "/* block"

    def test_strings_keeps_literals_but_not_their_interpolated_code(self):
        out = self.mask("strings")
        assert "'Colour(0x2) // not a comment'" in out
        assert "0x1" not in out and "0x3" not in out and "0x4" not in out
        assert out.split("\n")[4].split() == ["'x", "y'"]

    def test_flutter_masks_as_dart_does(self):
        assert FLUTTER.lexical_mask(self.LIB, DART_SOURCE, "code") == self.mask("code")

    def test_a_file_that_is_not_dart_answers_none(self):
        assert self.mask("code", path=Path("lib/a.py")) is None
        assert self.mask("code", path=Path("pubspec.yaml")) is None

    @pytest.mark.parametrize("text", ["x /* open", "final s = 'open\n", nested(17)])
    def test_text_it_cannot_finish_answers_none(self, text):
        assert self.mask("code", text) is None

    def test_an_unknown_region_is_a_programming_error(self):
        with pytest.raises(ValueError, match="any"):
            self.mask("any", "x\n")


class TestExecutableText:
    LIB = Path("lib/src/a.dart")

    def reduce(self, text, path=LIB):
        return DART.executable_text(path, text)

    BEFORE = "int f(int a) {\n  // why\n  return a + g('x  y');\n}\n"

    @pytest.mark.parametrize(
        "after",
        [
            "int f(int a) {\n  // because\n  return a + g('x  y');\n}\n",
            "/// Doc.\nint f(int a) {\n\n      return a + g('x  y'); /* note */\n}\n",
            "int f(int a)\n{\n  return a +\n    g('x  y');\n}\n",
        ],
    )
    def test_comments_blank_lines_and_layout_are_not_code(self, after):
        assert self.reduce(self.BEFORE) == self.reduce(after)

    @pytest.mark.parametrize(
        "after",
        [
            "int f(int a) {\n  return a + g('x y');\n}\n",
            "int f(int a) {\n  return a + g('x  z');\n}\n",
            "int f(int a) {\n  return a - g('x  y');\n}\n",
            "int f(int a) {\n  return a + g('x  y', 1);\n}\n",
        ],
    )
    def test_a_code_or_literal_change_is_a_change(self, after):
        assert self.reduce(self.BEFORE) != self.reduce(after)

    def test_strings_with_only_comments_between_them_are_kept_apart(self):
        assert self.reduce("'a' /* c */ 'b';\n") == self.reduce("'a'\n  'b';") == "'a' 'b' ;"

    def test_an_interpolated_expression_change_is_a_change(self):
        assert self.reduce("s = 'a ${b} c';\n") != self.reduce("s = 'a ${d} c';\n")
        assert self.reduce("s = 'a ${b} c';\n") == self.reduce("s = 'a ${b} c'; // ok\n")

    def test_a_file_that_is_not_dart_answers_none(self):
        assert self.reduce("x = 'http://a' + b\n", Path("app/mod.py")) is None

    @pytest.mark.parametrize("text", ["x /* open", "final s = 'open\n", nested(17)])
    def test_text_it_cannot_finish_answers_none(self, text):
        assert self.reduce(text) is None


class TestTheDeclarationReaderReadsTheRegions:
    """``carries_executable_code`` asks the same reader, and claims no more."""

    def write(self, tmp_path, text):
        path = tmp_path / "a.dart"
        path.write_text(text, encoding="utf-8")
        return path

    @pytest.mark.parametrize(
        "text",
        [
            "export 'http://example/a.dart'; // a comment\n",
            "export r'a\\b.dart';\nexport '$x.dart';\n",
            "/// Doc with a 'quote\nabstract class P {\n  void f(String s);\n}\n",
        ],
    )
    def test_inert(self, tmp_path, text):
        assert DART.carries_executable_code(self.write(tmp_path, text)) is False

    @pytest.mark.parametrize(
        "text",
        [
            "final s = 'a ${\"b ${'c'}\"} d';\n",
            "export 'a${b}.dart';\n",
            "abstract class P {\n  @A('${x}')\n  void f();\n}\n",
            nested(17) + ";\n",
        ],
    )
    def test_an_interpolation_never_reads_as_inert(self, tmp_path, text):
        assert DART.carries_executable_code(self.write(tmp_path, text)) is None


# -- workspace source areas (ADR-041 D8) -----------------------------------------


def package(root, rel=".", *, name="p", workspace=None, files=()):
    """A package folder: its ``pubspec.yaml`` and the files named under it."""
    folder = root / rel
    folder.mkdir(parents=True, exist_ok=True)
    body = f"name: {name}\n"
    if workspace is not None:
        body += "workspace:\n" + "".join(f"  - {entry}\n" for entry in workspace)
    (folder / "pubspec.yaml").write_text(body, encoding="utf-8")
    for file in files:
        path = folder / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("void f() {}\n", encoding="utf-8")
    return folder


def areas(adapter, root):
    answer = adapter.source_areas(root, None)
    return None if answer is None else [p.relative_to(root).as_posix() for p in answer]


class TestSourceAreas:
    def test_the_subdirectories_of_lib_src_never_test_or_tool(self, tmp_path):
        package(
            tmp_path,
            files=[
                "lib/src/ui/view.dart", "lib/src/data/store.dart", "lib/src/top.dart",
                "lib/src/.cache/x.dart", "lib/src/assets/readme.txt", "lib/p.dart",
                "test/src/ui/view_test.dart", "tool/gen/main.dart", "bin/p.dart",
            ],
        )
        assert areas(DART, tmp_path) == ["lib/src/data", "lib/src/ui"]

    @pytest.mark.parametrize(
        "files", [["lib/p.dart", "test/p_test.dart"], ["lib/src/a.dart", "lib/p.dart"]]
    )
    def test_a_package_with_no_lib_src_area_lists_lib(self, tmp_path, files):
        package(tmp_path, files=files)
        assert areas(DART, tmp_path) == ["lib"]

    def test_a_package_with_no_dart_library_lists_nothing(self, tmp_path):
        package(tmp_path, files=["bin/main.dart", "test/a_test.dart"])
        assert areas(DART, tmp_path) == []

    def test_each_workspace_member_never_test_or_tool(self, tmp_path):
        package(
            tmp_path,
            name="_",
            workspace=["packages/core", "packages/app", "tool/gen", "test/fixture"],
        )
        package(tmp_path, "packages/core", files=["lib/src/model/a.dart", "test/a_test.dart"])
        package(tmp_path, "packages/app", files=["lib/app.dart"])
        package(tmp_path, "tool/gen", files=["lib/src/emit/e.dart"])
        package(tmp_path, "test/fixture", files=["lib/src/fake/f.dart"])
        found = areas(DART, tmp_path)
        assert found == ["packages/app/lib", "packages/core/lib/src/model"]
        assert not any(
            part in {"test", "tool"} for area in found for part in area.split("/")
        )

    def test_flutter_reads_the_workspace_as_dart_does(self, tmp_path):
        package(tmp_path, name="_", workspace=["packages/core"])
        package(tmp_path, "packages/core", files=["lib/src/model/a.dart"])
        assert areas(FLUTTER, tmp_path) == areas(DART, tmp_path) == [
            "packages/core/lib/src/model"
        ]

    def test_a_glob_entry_names_each_package_it_matches(self, tmp_path):
        package(tmp_path, name="_", workspace=["packages/*"])
        package(tmp_path, "packages/a", files=["lib/src/x/a.dart"])
        package(tmp_path, "packages/b", files=["lib/b.dart"])
        (tmp_path / "packages" / "notes").mkdir()
        assert areas(DART, tmp_path) == ["packages/a/lib/src/x", "packages/b/lib"]

    def test_a_nested_workspace_is_read_through(self, tmp_path):
        package(tmp_path, name="_", workspace=["apps"], files=["lib/src/root/r.dart"])
        package(tmp_path, "apps", name="apps", workspace=["mobile"])
        package(tmp_path, "apps/mobile", files=["lib/src/screens/s.dart"])
        assert areas(DART, tmp_path) == ["apps/mobile/lib/src/screens", "lib/src/root"]

    def test_a_member_listed_twice_is_one_area(self, tmp_path):
        package(tmp_path, name="_", workspace=["pkg", "./pkg"])
        package(tmp_path, "pkg", files=["lib/src/a/a.dart"])
        assert areas(DART, tmp_path) == ["pkg/lib/src/a"]

    @pytest.mark.parametrize(
        "pubspec",
        [
            None,
            "name: [unclosed\n",
            "- a list\n",
            "",
            "name: p\nworkspace: packages\n",
            "name: p\nworkspace:\n  - {path: a}\n",
            "name: p\nworkspace:\n  - missing\n",
            "name: p\nworkspace:\n  - ../outside\n",
            "name: p\nworkspace:\n  - /abs/path\n",
        ],
    )
    def test_a_pubspec_it_cannot_read_answers_none(self, tmp_path, pubspec):
        (tmp_path / "lib" / "src" / "a").mkdir(parents=True)
        (tmp_path / "lib" / "src" / "a" / "a.dart").write_text("", encoding="utf-8")
        if pubspec is not None:
            (tmp_path / "pubspec.yaml").write_text(pubspec, encoding="utf-8")
        assert DART.source_areas(tmp_path, None) is None

    def test_a_member_whose_pubspec_cannot_be_read_answers_none(self, tmp_path):
        package(tmp_path, name="_", workspace=["pkg"])
        (tmp_path / "pkg").mkdir()
        (tmp_path / "pkg" / "pubspec.yaml").write_bytes(b"\xff\xfe")
        assert DART.source_areas(tmp_path, None) is None

    def test_an_empty_workspace_is_the_root_package_alone(self, tmp_path):
        (tmp_path / "pubspec.yaml").write_text("name: p\nworkspace:\n", encoding="utf-8")
        (tmp_path / "lib").mkdir()
        (tmp_path / "lib" / "p.dart").write_text("", encoding="utf-8")
        assert areas(DART, tmp_path) == ["lib"]


# -- the hazards read from a command (ADR-041 D6, DEC_ADR_041_I6) ----------------

CANNOT_TELL = "cannot tell whether a device is named"


def read_command(command, adapter=FLUTTER, **kwargs):
    reading = adapter.command_reading(command, **kwargs)
    return [h.id for h in reading.hazards], list(reading.notes)


class TestUpdateGoldens:
    @pytest.mark.parametrize("command", [
        "flutter test --update-goldens",
        "flutter test test/golden_test.dart --update-goldens --coverage",
        "/opt/flutter/bin/flutter test --update-goldens",
        "cd app && flutter test --update-goldens",
    ])
    def test_the_token_in_a_flutter_test_is_the_hazard(self, command):
        assert "flutter_test.update_goldens" in read_command(command)[0]

    @pytest.mark.parametrize("command", [
        "flutter test", "flutter test --update-goldens-later", "dart test --update-goldens",
        "flutter build macos --update-goldens", "flutter test; echo --update-goldens",
    ])
    def test_anything_else_is_not(self, command):
        assert "flutter_test.update_goldens" not in read_command(command)[0]

    def test_it_can_overstate(self):
        (hazard,) = [h for h in FLUTTER.hazards() if h.id == "flutter_test.update_goldens"]
        assert hazard.can_overstate is True and hazard.command

    def test_a_pure_dart_project_does_not_read_it(self):
        assert read_command("flutter test --update-goldens", DART) == ([], [])


class TestNoExplicitDevice:
    HAZARD = "flutter.no_explicit_device"

    @pytest.mark.parametrize("command", [
        "flutter test integration_test",
        "flutter test integration_test/app_test.dart",
        "flutter test ./integration_test/app_test.dart --coverage",
        "flutter drive --target=test_driver/app.dart",
        "flutter run",
        "/opt/flutter/bin/flutter run --release",
    ])
    def test_a_device_run_naming_none_is_the_hazard(self, command):
        assert read_command(command) == ([self.HAZARD], [])

    @pytest.mark.parametrize("command", [
        "flutter test integration_test -d macos",
        "flutter test integration_test -dmacos",
        "flutter test integration_test --device-id macos",
        "flutter test integration_test --device-id=macos",
        "flutter -d macos run",
        "flutter drive -d emulator-5554 --target=test_driver/app.dart",
    ])
    def test_a_named_device_is_not(self, command):
        assert read_command(command) == ([], [])

    @pytest.mark.parametrize("command", [
        "flutter build macos", "flutter build apk --release", "flutter test",
        "flutter test test/widget_test.dart", "flutter analyze", "flutter pub get", "flutter",
    ])
    def test_a_build_or_a_host_run_never_is(self, command):
        assert read_command(command) == ([], [])

    @pytest.mark.parametrize("command", ["dart test", "dart analyze", "/usr/bin/dart run x"])
    def test_a_dart_command_chooses_no_device_and_is_not_noted(self, command):
        assert read_command(command) == ([], [])

    @pytest.mark.parametrize("command", [
        "tool/vm_windows.sh integration", "fvm flutter run", "FOO=1 flutter run",
        "make it", "flutter test 'integration_test",
    ])
    def test_a_command_it_cannot_read_is_noted_and_raises_nothing(self, command):
        assert read_command(command) == ([], [CANNOT_TELL])

    def test_a_declared_device_skips_the_question(self):
        assert read_command("tool/vm.sh it", device_named=True) == ([], [])
        assert read_command("flutter run", device_named=True) == ([], [])

    def test_its_safe_default_holds(self):
        (hazard,) = [h for h in FLUTTER.hazards() if h.id == self.HAZARD]
        assert hazard.can_overstate is None and hazard.may_overstate

    def test_the_hazard_reaches_a_recorded_result(self):
        reading = FLUTTER.command_reading("flutter run")
        result = reading.applied(FLUTTER.read_run("00:01 +1: All tests passed!", "", 0))
        assert [h.id for h in result.hazards] == [self.HAZARD] and not result.trustworthy


# -- the markers (ADR-041 D7, DEC_ADR_041_I6) --------------------------------------


def markers(text, rel="lib/a.dart", adapter=DART):
    found = adapter.markers(Path(rel), text)
    return None if found is None else [(m.kind, m.name, m.line) for m in found]


class TestSourceMarkers:
    def test_ignore_names_one_marker_each(self):
        text = "f(); // ignore: unused_element, dead_code\n//ignore:a\n"
        assert markers(text) == [
            ("suppression", "unused_element", 1), ("suppression", "dead_code", 1),
            ("suppression", "a", 2),
        ]

    def test_ignore_for_file_likewise(self):
        assert markers("// ignore_for_file: type=lint, avoid_print\n") == [
            ("suppression", "type=lint", 1), ("suppression", "avoid_print", 1),
        ]

    def test_a_reason_after_a_name_is_not_a_name(self):
        assert markers("// ignore: a because it is fine\n") == [("suppression", "a", 1)]

    def test_a_doc_comment_is_read_as_the_analyzer_reads_it(self):
        assert markers("/// ignore: a\n") == [("suppression", "a", 1)]

    def test_ignore_in_a_string_or_in_code_is_not_a_marker(self):
        assert markers("final s = '// ignore: a';\nfinal ignore = 1;\n") == []

    def test_coverage_ignores_each_a_name(self):
        text = (
            "// coverage:ignore-file\n"
            "f(); // coverage:ignore-line\n"
            "/* coverage:ignore-start */\n"
            "// coverage:ignore-end\n"
            "final s = '// coverage:ignore-line';\n"
        )
        assert markers(text) == [
            ("coverage_ignore", "ignore-file", 1), ("coverage_ignore", "ignore-line", 2),
            ("coverage_ignore", "ignore-start", 3), ("coverage_ignore", "ignore-end", 4),
        ]

    def test_auto_update_golden_files_set_in_code(self):
        text = (
            "void main() {\n  autoUpdateGoldenFiles = true;\n"
            "  // autoUpdateGoldenFiles = true;\n"
            "  final s = 'autoUpdateGoldenFiles = true';\n"
            "  autoUpdateGoldenFiles = false;\n}\n"
        )
        assert markers(text) == [("update_goldens", "autoUpdateGoldenFiles", 2)]

    def test_a_file_the_reader_cannot_finish_is_unreadable(self):
        assert markers("// ignore: a\nfinal s = 'open;\n") is None

    def test_another_language_is_none(self):
        assert markers("# noqa", rel="a.py") is None

    def test_flutter_reads_them_too(self):
        assert markers("// ignore: a\n", adapter=FLUTTER) == [("suppression", "a", 1)]

    def test_markers_is_offered(self):
        assert "markers" in DART.guideline_engines and "markers" in FLUTTER.guideline_engines


OPTIONS = "analysis_options.yaml"


class TestTheOptionsFile:
    def test_each_silenced_lint_and_exclude_is_a_suppression(self):
        text = (
            "include: package:flutter_lints/flutter.yaml\n"
            "analyzer:\n"
            "  exclude:\n"
            "    - lib/gen/**\n"
            "    - '**/*.g.dart'\n"
            "  errors:\n"
            "    dead_code: ignore\n"
            "    todo: info\n"
            "linter:\n"
            "  rules:\n"
            "    avoid_print: false\n"
            "    prefer_const: true\n"
        )
        assert markers(text, OPTIONS) == [
            ("suppression", "lib/gen/**", 4), ("suppression", "**/*.g.dart", 5),
            ("suppression", "dead_code", 7), ("suppression", "avoid_print", 11),
        ]

    def test_a_nested_options_file_is_read(self):
        assert markers("linter:\n  rules:\n    a: false\n", "pkg/analysis_options.yaml") == [
            ("suppression", "a", 3)]

    @pytest.mark.parametrize("text", [
        "", "linter:\n  rules: [a, b]\n", "analyzer: null\n", "- a\n",
        "analyzer:\n  errors: [a]\n  exclude: lib\n", "linter:\n  rules:\n    7: false\n",
        "linter:\n  rules:\n    a: {b: false}\n", "linter:\n  rules:\n    a: !odd false\n",
    ])
    def test_another_shape_holds_no_marker(self, text):
        assert markers(text, OPTIONS) == []

    def test_text_that_is_not_yaml_is_unreadable(self):
        assert markers("analyzer: [\n", OPTIONS) is None

    def test_another_yaml_file_is_none(self):
        assert markers("a: 1\n", "pubspec.yaml") is None


class TestGenerated:
    HEADER = "// GENERATED CODE - DO NOT MODIFY BY HAND"

    def test_the_build_runner_header_on_the_first_non_blank_line(self):
        assert DART.is_generated(Path("lib/a.g.dart"), f"\n\n{self.HEADER}\n\npart of 'a.dart';\n")

    def test_the_header_later_is_not(self):
        assert not DART.is_generated(Path("lib/a.dart"), f"import 'x';\n{self.HEADER}\n")

    def test_another_file_never_is(self):
        assert not DART.is_generated(Path("a.py"), self.HEADER)
        assert not DART.is_generated(Path("lib/a.dart"), "")
