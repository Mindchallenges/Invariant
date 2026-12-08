"""ADR-041 increment 5 — failing tests and scope (D9, DEC_ADR_041_I5).

Dart and Flutter name a red run's failing tests from the reporter's
``Failing tests:`` list, re-run each one alone through a selector the adapter
builds from the project's ``commands.test_one`` template, and read a
``dart test`` run's scope. The first class runs a real ``dart test`` in a
fixture package, skipped where no Dart is on the path or ``package:test`` is
not in the pub cache; the rest read recorded output.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import date

import pytest

from invariant.adapters import get_adapter
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.store import JsonStore
from invariant.domains.sweep import SweepDomain

DART = get_adapter("dart")
FLUTTER = get_adapter("flutter")

#: Names that break a naive selector: double quotes, every regex character,
#: an apostrophe, a group's name joined to its test's, and a name that is a
#: prefix of another, which ``--plain-name`` cannot tell apart.
NAMES_TEST = r"""import 'package:test/test.dart';

void main() {
  test('plain ok', () => expect(1, 1));
  test('plain ok 2', () => expect(1, 2));
  test('has "double" quotes', () => expect(1, 2));
  test('pipe | and [brackets] (parens) .*+?^\$ {braces} back\\slash', () => expect(1, 2));
  test("it's an apostrophe", () => expect(1, 2));
  group('a group', () {
    test('inner :: part', () => expect(1, 2));
  });
}
"""

PUBSPEC = """name: fixture_pkg
environment:
  sdk: ^3.0.0
dev_dependencies:
  test: any
"""

FAILING = [
    "test/names_test.dart::a group inner :: part",
    'test/names_test.dart::has "double" quotes',
    "test/names_test.dart::it's an apostrophe",
    "test/names_test.dart::pipe | and [brackets] (parens) .*+?^$ {braces} back\\slash",
    "test/names_test.dart::plain ok 2",
]


@pytest.fixture(scope="module")
def package(tmp_path_factory):
    if shutil.which("dart") is None:
        pytest.skip("no dart on the path")
    root = tmp_path_factory.mktemp("fixture_pkg")
    (root / "pubspec.yaml").write_text(PUBSPEC, encoding="utf-8")
    (root / "test").mkdir()
    (root / "test" / "names_test.dart").write_text(NAMES_TEST, encoding="utf-8")
    got = subprocess.run(
        ["dart", "pub", "get", "--offline"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    if got.returncode != 0:
        pytest.skip("package:test is not in the pub cache: " + got.stderr[-200:])
    return root


def _run(command, root):
    proc = subprocess.run(
        command, shell=True, cwd=root, capture_output=True, text=True, check=False
    )
    return proc, DART.read_run(proc.stdout, proc.stderr, proc.returncode)


class TestARealDartRun:
    def test_the_failing_tests_are_named_by_path_and_full_name(self, package):
        proc, result = _run("dart test", package)
        assert result.total == 6 and result.failed == 5
        assert DART.failing_test_ids(proc.stdout, proc.stderr, None, root=package) == FAILING

    @pytest.mark.parametrize("test_id", FAILING)
    def test_each_failing_test_re_runs_alone_through_its_selector(self, package, test_id):
        selector = DART.selector_for(test_id, "dart test {selector}")
        proc, result = _run(f"dart test {selector}", package)
        assert (result.total, result.failed) == (1, 1), proc.stdout[-400:]
        assert DART.failing_test_ids(proc.stdout, proc.stderr, None, root=package) == [test_id]

    def test_a_name_that_prefixes_another_runs_only_itself(self, package):
        selector = DART.selector_for("test/names_test.dart::plain ok", "dart test {selector}")
        _proc, anchored = _run(f"dart test {selector}", package)
        assert (anchored.total, anchored.passed) == (1, True)
        # Why not --plain-name: it is a substring, and runs both.
        _proc, plain = _run("dart test test/names_test.dart --plain-name 'plain ok'", package)
        assert plain.total == 2


# -- failing_test_ids on recorded output ------------------------------------


def _project(tmp_path, *files):
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("void main() {}\n", encoding="utf-8")
    return tmp_path


def _output(*entries, summary="00:01 +1 -1: Some tests failed."):
    listing = "".join(f"  {entry}\n" for entry in entries)
    return f"{summary}\n\nFailing tests:\n{listing}\n"


class TestFailingTestIds:
    def test_flutter_prints_absolute_paths_and_they_are_made_relative(self, tmp_path):
        root = _project(tmp_path, "test/a_test.dart")
        out = _output(f"{root.resolve()}/test/a_test.dart: g it's red")
        assert FLUTTER.failing_test_ids(out, "", None, root=root) == [
            "test/a_test.dart::g it's red"
        ]

    def test_an_absolute_path_through_another_spelling_of_the_root(self, tmp_path):
        real = _project(tmp_path / "real", "test/a_test.dart")
        link = tmp_path / "link"
        link.symlink_to(real)
        out = _output(f"{real.resolve()}/test/a_test.dart: x")
        assert FLUTTER.failing_test_ids(out, "", None, root=link) == ["test/a_test.dart::x"]

    def test_a_path_outside_the_project_leaves_the_whole_run_unnamed(self, tmp_path):
        root = _project(tmp_path / "proj", "test/a_test.dart")
        out = _output(
            "test/a_test.dart: fine",
            f"{tmp_path}/elsewhere/test/b_test.dart: outside",
        )
        assert FLUTTER.failing_test_ids(out, "", None, root=root) is None

    def test_a_relative_path_naming_no_file_leaves_the_run_unnamed(self, tmp_path):
        root = _project(tmp_path, "packages/a/test/a_test.dart")
        out = _output("test/a_test.dart: printed relative to the package folder")
        assert DART.failing_test_ids(out, "", None, root=root) is None

    def test_several_runs_are_read_together_each_identity_once(self, tmp_path):
        root = _project(tmp_path, "test/a_test.dart", "test/b_test.dart")
        out = _output("test/a_test.dart: one", "test/b_test.dart: two") + _output(
            "test/b_test.dart: two", "test/b_test.dart: three"
        )
        assert DART.failing_test_ids(out, "", None, root=root) == [
            "test/a_test.dart::one",
            "test/b_test.dart::two",
            "test/b_test.dart::three",
        ]

    def test_terminal_colour_is_dropped(self, tmp_path):
        root = _project(tmp_path, "test/a_test.dart")
        out = "\x1b[31mFailing tests:\x1b[0m\n  \x1b[1mtest/a_test.dart: x\x1b[0m\n"
        assert DART.failing_test_ids(out, "", None, root=root) == ["test/a_test.dart::x"]

    def test_a_red_run_with_no_list_is_unnamed(self, tmp_path):
        out = "00:01 +1 -1: Some tests failed.\n"
        assert DART.failing_test_ids(out, "", None, root=tmp_path) is None

    def test_a_green_run_names_no_failing_test(self, tmp_path):
        out = "00:01 +3: All tests passed!\n00:01 +2 ~1: All tests passed!\n"
        assert DART.failing_test_ids(out, "", None, root=tmp_path) == []

    def test_output_with_no_summary_and_no_list_is_unnamed(self, tmp_path):
        assert DART.failing_test_ids("Failed to load", "", None, root=tmp_path) is None

    def test_an_indented_line_of_another_shape_leaves_the_run_unnamed(self, tmp_path):
        root = _project(tmp_path, "test/a_test.dart")
        out = _output("test/a_test.dart: one", "something else entirely")
        assert DART.failing_test_ids(out, "", None, root=root) is None

    def test_a_list_naming_nothing_is_unnamed(self, tmp_path):
        assert DART.failing_test_ids(_output(), "", None, root=tmp_path) is None

    def test_with_no_root_nothing_can_be_placed(self, tmp_path):
        _project(tmp_path, "test/a_test.dart")
        assert DART.failing_test_ids(_output("test/a_test.dart: x"), "", None) is None

    def test_the_other_readers_take_the_root_and_read_nothing_from_it(self, tmp_path):
        out = "FAILED tests/t.py::test_x - boom\n"
        assert get_adapter("python").failing_test_ids(out, "", None, root=tmp_path) == [
            "tests/t.py::test_x"
        ]
        assert get_adapter("swift").failing_test_ids("", "", None, root=tmp_path) is None
        assert get_adapter("generic").failing_test_ids(out, "", None, root=tmp_path) is None


class TestPlacedPath:
    def test_absolute_inside_relative_and_outside(self, tmp_path):
        from invariant.adapters.base import placed_path

        root = tmp_path / "proj"
        root.mkdir()
        assert placed_path(str(root / "a" / "b.dart"), root) == "a/b.dart"
        assert placed_path("a/./b.dart", root) == "a/b.dart"
        assert placed_path(str(tmp_path / "other.dart"), root) is None
        assert placed_path("../other.dart", root) is None


# -- selector_for ---------------------------------------------------------------


class TestSelectorFor:
    def test_the_base_quotes_the_identity_as_one_shell_word(self):
        python = get_adapter("python")
        assert python.selector_for("tests/t.py::test_x", "pytest {selector}") == (
            "tests/t.py::test_x"
        )
        assert python.selector_for("tests/t.py::test_x[a b]", None) == "'tests/t.py::test_x[a b]'"

    @pytest.mark.parametrize("adapter", [DART, FLUTTER])
    @pytest.mark.parametrize(
        "template", ["dart test {selector}", "flutter test --coverage {selector}"]
    )
    def test_either_runner_gets_an_anchored_escaped_name(self, adapter, template):
        assert adapter.selector_for("test/a_test.dart::g it's (x)", template) == (
            "test/a_test.dart --name '^g it'\"'\"'s \\(x\\)$'"
        )

    def test_every_regex_character_is_escaped_and_nothing_else(self):
        selector = DART.selector_for(r"test/a_test.dart::\^$.*+?()[]{}| -,#d", "dart test {selector}")
        assert selector == r"test/a_test.dart --name '^\\\^\$\.\*\+\?\(\)\[\]\{\}\| -,#d$'"

    def test_a_path_needing_quotes_is_quoted(self):
        assert DART.selector_for("test/my dir/a_test.dart::x", "dart test {selector}") == (
            "'test/my dir/a_test.dart' --name '^x$'"
        )

    def test_a_name_holding_a_double_colon_keeps_it(self):
        assert DART.selector_for("test/a_test.dart::A::b", "dart test {selector}") == (
            "test/a_test.dart --name '^A::b$'"
        )

    @pytest.mark.parametrize(
        "template",
        [
            "tool/test_packages.sh {selector}",
            "fvm flutter test {selector}",
            "FOO=1 dart test {selector}",
            "dart run test {selector}",
            "dart",
            "dart test 'unclosed {selector}",
            "",
            None,
        ],
    )
    def test_a_template_not_led_by_a_dart_runner_gets_none(self, template):
        assert DART.selector_for("test/a_test.dart::x", template) is None

    def test_an_identity_of_another_shape_gets_none(self):
        assert DART.selector_for("tests/t.py::test_x", "dart test {selector}") is None


# -- test_scope_of ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("tokens", "scope"),
    [
        ([], "full"),
        (["--reporter", "expanded"], "full"),
        (["--reporter=json", "-r", "compact", "-rexpanded"], "full"),
        (["--coverage-path", "out/lcov.info"], "full"),
        (["--coverage-path=out/lcov.info", "--concurrency=4", "-j", "2", "-j8"], "full"),
        (["--coverage"], "full"),
        (["--coverage=coverage", "--no-pub"], "full"),
        (["test/a_test.dart"], "scoped"),
        (["--reporter", "expanded", "test/a_test.dart"], "scoped"),
        (["--name", "x"], "scoped"),
        (["--name=x"], "scoped"),
        (["-n", "x"], "scoped"),
        (["-nx"], "scoped"),
        (["--plain-name", "x"], "scoped"),
        (["-N", "x"], "scoped"),
        (["--tags", "slow"], "scoped"),
        (["-t", "slow"], "scoped"),
        (["--exclude-tags=slow"], "scoped"),
        (["-x", "slow"], "scoped"),
        (["--platform", "chrome"], None),
        (["--platform=chrome"], None),
        (["--coverage", "coverage"], None),
        (["--"], None),
        (["--reporter"], None),
        (["--unknown", "--name", "x"], "scoped"),
    ],
)
def test_a_dart_test_run_s_scope(tokens, scope):
    assert DART.test_scope_of(tokens) == scope
    assert FLUTTER.test_scope_of(tokens) == scope


def test_strictness_stays_cannot_tell(tmp_path):
    assert DART.expected_failures_are_strict(tmp_path, ["test/a_test.dart"]) is None


# -- the sweep re-runs a red through the adapter's selector ----------------------


TODAY = date(2026, 12, 9)
GREEN = "00:01 +2: All tests passed!\n"


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


@pytest.fixture
def dart_project(tmp_path):
    root = tmp_path / "proj"
    (root / "test").mkdir(parents=True)
    (root / "test" / "a_test.dart").write_text("void main() {}\n", encoding="utf-8")
    (root / "pubspec.yaml").write_text("name: demo\n", encoding="utf-8")
    (root / "docs" / "backlog").mkdir(parents=True)
    (root / "docs" / "backlog" / ".keep").write_text("", encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    return root


def _manifest(root, test_one):
    body = {
        "version": 1,
        "project": {"name": "demo", "ecosystems": ["dart"]},
        "commands": {"test": "dart test", "test_one": test_one, "coverage": None},
        "items": {"backend": "markdown", "path": "docs/backlog"},
        "methodology": {
            "gates": {"schedule": {"cadence_days": 7, "gates": ["test.all_pass"]}}
        },
    }
    return Manifest.from_raw(body, root=root, path=root / MANIFEST_RELPATH, env={})


class DartSuite:
    """Answers ``dart test`` as the reporter would: green, or one red test."""

    def __init__(self, red: bool):
        self.red = red
        self.calls: list[str] = []

    def __call__(self, command, root):
        self.calls.append(command)
        if command == "dart test" and not self.red:
            return subprocess.CompletedProcess(command, 0, GREEN, "")
        if command == "dart test":
            out = _output(f"{os.path.realpath(root)}/test/a_test.dart: it's [red]")
            return subprocess.CompletedProcess(command, 1, out, "")
        return subprocess.CompletedProcess(
            command, 1, "00:00 +0 -1: Some tests failed.\n", ""
        )


def _sweep(root, test_one, red):
    m = _manifest(root, test_one)
    suite = DartSuite(red)
    report = SweepDomain(m, JsonStore(m.state_root), runner=suite, today=TODAY).run()
    return report, suite


class TestTheSweepReRun:
    def test_a_new_red_re_runs_alone_through_the_adapter_s_selector(self, dart_project):
        _sweep(dart_project, "dart test {selector}", red=False)
        report, suite = _sweep(dart_project, "dart test {selector}", red=True)
        assert suite.calls[1:] == [
            "dart test test/a_test.dart --name '^it'\"'\"'s \\[red\\]$'"
        ]
        assert [f["key"] for f in report.filed] == ["test:test/a_test.dart::it's [red]"]

    def test_a_script_test_one_gets_no_selector_and_the_red_is_kept(self, dart_project):
        _sweep(dart_project, "tool/test_packages.sh {selector}", red=False)
        report, suite = _sweep(dart_project, "tool/test_packages.sh {selector}", red=True)
        assert suite.calls == ["dart test"]
        assert [f["key"] for f in report.filed] == ["test:test/a_test.dart::it's [red]"]
        assert any("could not be re-run alone" in note for note in report.notes)
