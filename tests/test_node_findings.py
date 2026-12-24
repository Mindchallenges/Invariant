"""ADR-045 increment 2: what tsc, ESLint and Next.js found (DEC_ADR_045_I2).

``NodeAdapter.lint_findings`` reads the type checker's plain and pretty forms,
ESLint's default report and the type error Next.js prints when a build stops
at one. The forms of the first two are those TypeScript 7.1 and ESLint 10.17
printed on a scratch project; Next.js's follows its own source (16.5,
``diagnosticFormatter``). The samples are cut small, over a made-up "Website".
"""

from __future__ import annotations

from pathlib import Path

import pytest

from invariant.adapters import get_adapter
from invariant.adapters.base import LintFinding

NODE = get_adapter("node")

BANNER = "\n> website@1.0.0 lint\n> tsc --noEmit && eslint .\n\n"

TSC = """\
src/cart.ts(3,7): error TS2322: Type 'string' is not assignable to type 'number'.
app/(shop)/page.tsx(12,1): error TS2345: Argument of type '{ a: string; }' is not assignable.
  Types of property 'a' are incompatible.
    Type 'string' is not assignable to type 'number'.
"""

PRETTY = """\
\x1b[96msrc/cart.ts\x1b[0m:\x1b[93m3\x1b[0m:\x1b[93m7\x1b[0m - \x1b[91merror\x1b[0m\x1b[90m TS2322: \x1b[0mType 'string' is not assignable to type 'number'.

\x1b[7m3\x1b[0m const n: number = "a"
\x1b[7m \x1b[0m \x1b[91m      ~\x1b[0m

  \x1b[96msrc/price.ts\x1b[0m:\x1b[93m1\x1b[0m:\x1b[93m1\x1b[0m - The expected type comes from here
    \x1b[7m1\x1b[0m type Price = number
    \x1b[7m \x1b[0m \x1b[96m~~~~\x1b[0m

\x1b[96msrc/price.ts\x1b[0m:\x1b[93m10\x1b[0m:\x1b[93m2\x1b[0m - \x1b[91merror\x1b[0m\x1b[90m TS1005: \x1b[0m';' expected.

\x1b[7m10\x1b[0m
\x1b[7m  \x1b[0m \x1b[91m\x1b[0m


Found 2 errors in 2 files.

Errors  Files
     1  src/cart.ts\x1b[90m:3\x1b[0m
     1  src/price.ts\x1b[90m:10\x1b[0m
"""


def website(tmp_path: Path) -> Path:
    root = tmp_path / "website"
    for rel in ("src/cart.ts", "src/price.ts", "app/(shop)/page.tsx"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("", encoding="utf-8")
    return root


def eslint(root: Path) -> str:
    """ESLint's report on two files, laid out as its table pads it."""
    return f"""
{root}/src/cart.ts
  3:7   error    'n' is assigned a value but never used  @typescript-eslint/no-unused-vars
  9:12  warning  Unexpected console statement            no-console

{root}/src/price.ts
  0:0  error  Parsing error: ';' expected

✖ 3 problems (2 errors, 1 warning)
  1 error and 0 warnings potentially fixable with the `--fix` option.

"""


def eslint_long(root: Path) -> str:
    """A message of several lines, as the React rules write theirs: it names a
    file and a place of its own, and the rule stands at its end."""
    return f"""
{root}/app/(shop)/page.tsx
  5:3  error  Error: Cannot access refs during render

React refs are values that are not needed for rendering.

{root}/app/(shop)/page.tsx:5:3
  4 |   const seen = useRef(0)
> 5 |   seen.current += 1
    |   ^^^^^^^^^^^^ Cannot update ref during render  react-hooks/refs
  7:1  error  Unexpected var  no-var

✖ 2 problems (2 errors, 0 warnings)

"""


NEXT = """\
Failed to type check.

./src/cart.ts:3:7
Type error: Type 'string' is not assignable to type 'number'.

  2 |
> 3 | const n: number = "a"
    |       ^
"""


def read(root: Path, stdout: str, stderr: str = ""):
    return NODE.lint_findings(stdout, stderr, root)


def places(found) -> list:
    return [(f.path, f.line, f.code) for f in found]


class TestTheTypeChecker:
    def test_the_plain_form(self, tmp_path):
        found = read(website(tmp_path), BANNER + TSC)
        assert found == [
            LintFinding("src/cart.ts", 3, "TS2322",
                        "Type 'string' is not assignable to type 'number'."),
            LintFinding("app/(shop)/page.tsx", 12, "TS2345",
                        "Argument of type '{ a: string; }' is not assignable."),
        ]

    def test_the_pretty_form(self, tmp_path):
        found = read(website(tmp_path), PRETTY)
        assert places(found) == [("src/cart.ts", 3, "TS2322"), ("src/price.ts", 10, "TS1005")]
        assert found[1].message == "';' expected."

    @pytest.mark.parametrize("closing", [
        "Found 1 error in src/cart.ts:3\n", "Found 1 error.\n",
    ])
    def test_the_pretty_form_s_other_closing_lines(self, tmp_path, closing):
        text = "src/cart.ts:3:7 - error TS1: m\n\n3 let\n  ~~~\n\n\n" + closing
        assert places(read(website(tmp_path), text)) == [("src/cart.ts", 3, "TS1")]

    def test_a_pretty_report_whose_count_does_not_agree_is_not_read(self, tmp_path):
        root = website(tmp_path)
        assert read(root, PRETTY.replace("Found 2 errors", "Found 3 errors")) is None
        assert read(root, PRETTY.split("Found 2")[0]) is None

    def test_an_error_that_names_no_file_is_not_read(self, tmp_path):
        assert read(website(tmp_path), "error TS18003: No inputs were found.\n") is None

    def test_a_path_that_names_no_file_here_is_not_read(self, tmp_path):
        """A type check run from a folder below prints paths relative to it."""
        assert read(website(tmp_path), "cart.ts(3,7): error TS2322: m\n") is None


class TestEslint:
    def test_the_default_report(self, tmp_path):
        root = website(tmp_path)
        assert read(root, BANNER + eslint(root)) == [
            LintFinding("src/cart.ts", 3, "@typescript-eslint/no-unused-vars",
                        "'n' is assigned a value but never used"),
            LintFinding("src/cart.ts", 9, "no-console", "Unexpected console statement"),
            LintFinding("src/price.ts", 1, "eslint", "Parsing error: ';' expected"),
        ]

    def test_a_message_of_several_lines_is_one_finding(self, tmp_path):
        root = website(tmp_path)
        found = read(root, eslint_long(root))
        assert places(found) == [("app/(shop)/page.tsx", 5, "react-hooks/refs"),
                                 ("app/(shop)/page.tsx", 7, "no-var")]
        assert found[0].message == "Error: Cannot access refs during render"

    def test_a_report_whose_count_does_not_agree_is_not_read(self, tmp_path):
        root = website(tmp_path)
        assert read(root, eslint(root).replace("✖ 3 problems", "✖ 4 problems")) is None
        assert read(root, eslint(root).split("✖")[0]) is None

    def test_a_file_named_with_nothing_under_it_is_not_read(self, tmp_path):
        root = website(tmp_path)
        assert read(root, f"{root}/src/cart.ts\n\n✖ 0 problems (0 errors, 0 warnings)\n") is None

    def test_after_the_type_checker_in_one_run(self, tmp_path):
        root = website(tmp_path)
        assert len(read(root, BANNER + TSC + eslint(root))) == 5
        assert len(read(root, PRETTY + eslint(root))) == 5

    def test_a_linter_that_broke_off_is_not_read(self, tmp_path):
        """Beside another tool's findings an empty report would read as clean."""
        assert read(website(tmp_path), TSC, "\nOops! Something went wrong! :(\n\nESLint: 10.17.0\n") is None


class TestNext:
    @pytest.mark.parametrize("on_error", [True, False])
    def test_the_type_error_of_a_build(self, tmp_path, on_error):
        progress = "▲ Next.js 16.5.3 (Turbopack)\n\n✓ Compiled successfully in 2.1s\n  Running TypeScript ...\n"
        streams = (progress, NEXT) if on_error else (progress + NEXT, "")
        assert read(website(tmp_path), *streams) == [
            LintFinding("src/cart.ts", 3, "type-error",
                        "Type 'string' is not assignable to type 'number'."),
        ]

    def test_a_type_error_without_a_line_is_not_read(self, tmp_path):
        text = 'app/(shop)/page.tsx\nType error: Page "app/(shop)/page.tsx" has an invalid export.\n'
        assert read(website(tmp_path), "", text) is None
        assert read(website(tmp_path), text) is None


class TestWhatItCannotAccountFor:
    @pytest.mark.parametrize("stdout", ["", BANNER, "\n\n"])
    def test_a_clean_run_names_no_finding(self, tmp_path, stdout):
        assert read(website(tmp_path), stdout) == []

    @pytest.mark.parametrize("line", [
        "Checked 14 files in 3ms. No fixes applied.",
        "  3:7  error  'n' is never used  no-unused-vars",
        "✖ 3 problems (2 errors, 1 warning)",
        "Found 2 errors in 2 files.",
        "Something no tool here prints",
    ])
    def test_one_unknown_line_leaves_the_whole_run_unread(self, tmp_path, line):
        root = website(tmp_path)
        assert read(root, line + "\n") is None
        assert read(root, eslint(root) + line + "\n") is None

    def test_the_runner_s_chatter_on_the_standard_error_is_not_read(self, tmp_path):
        noise = "npm warn config old\n(node:1) ExperimentalWarning: x\n"
        assert read(website(tmp_path), "", noise) == []

    def test_a_file_outside_the_project_is_left_out(self, tmp_path):
        assert read(website(tmp_path), "../shared/a.ts(1,1): error TS1: m\n") == []
