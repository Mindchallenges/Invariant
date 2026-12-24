"""ADR-045 increment 2: a TypeScript file with nothing to run (DEC_ADR_045_I2).

Vitest gives a file of types alone no coverage row, so the floor would ask for
one no test can earn. ``carries_executable_code`` says "no" for such a file,
and only for one: a "no" about live code would pass it unmeasured, so every
doubt below stays ``None``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from invariant.adapters import get_adapter
from invariant.core.rules import RuleContext, evaluate

NODE = get_adapter("node")


def answer(tmp_path: Path, text: str, name: str = "types.ts"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return NODE.carries_executable_code(path, Path("src") / name)


TYPES = """\
// The words of the cart. const total = 1
import type { Price } from './price'
import type Money from "./money";
import type * as units from './units'
/* function never() {} */
export interface Line<T = string> extends Base<T> {
  price: Price
  'a}b': `${number}-{`
  add(other: Line): void
}

type Id = string
export type Size =
  | 'small'
  | { of: Id; run: () => void }
export type Pick2<T, K extends keyof T> = {
  [P in K]: T[P]
};
type Test<T> = T extends string
  ? 'yes'
  : Map<
      string,
      number
    >
type Act = (a: number) =>
  void
export type { Money, Price }
export type { Unit } from './units'
export type * from './more'
export type * as more from './more';
declare const version: string
declare let count: number, other: string
declare function track(
  name: string,
): void
declare global {
  interface Window { app: { id: Id } }
}
declare module '*.svg'
declare module 'old' { const x: number; export default x }
declare namespace Deep.Er { function f(): void }
export declare class Shop<T> extends Base<T> { open(): void }
declare abstract class Plan { abstract go(): void }
declare enum Kind { A }
declare const enum Level { Low = 1 }
declare type Old = number; declare interface Older { a: 1 }
"""


class TestInert:
    @pytest.mark.parametrize("name", ["types.mts", "types.cts", "types.d.mts"])
    def test_a_module_file_of_types_alone(self, tmp_path, name):
        assert answer(tmp_path, TYPES, name) is False
        assert answer(tmp_path, "export const a = 1\n", name) is None

    @pytest.mark.parametrize("name", ["a.mjs", "a.cjs", "a.js"])
    def test_javascript_holds_no_types_so_nothing_is_said_of_it(self, tmp_path, name):
        assert answer(tmp_path, "// only a comment\n", name) is None

    def test_a_file_of_types_alone(self, tmp_path):
        assert answer(tmp_path, TYPES) is False

    @pytest.mark.parametrize("statement", [
        "interface A { a: 1 }", "type A = 1", "export type A = { b(): void };",
        "import type A from 'a'", "import type from from 'a'", "import type { A } from 'a';",
        "export type { A }", "declare const a: 1", "declare module 'a'",
    ])
    def test_each_statement_alone(self, tmp_path, statement):
        assert answer(tmp_path, statement) is False
        assert answer(tmp_path, statement + "\n", "types.tsx") is False

    @pytest.mark.parametrize("text", ["", "// only a comment: run()\n", "/* const a = 1 */"])
    def test_a_file_with_no_statement_at_all(self, tmp_path, text):
        assert answer(tmp_path, text) is False


#: Every one of these runs something, or could.
LIVE = [
    "const a = 1", "export const a = 1", "let a", "enum A { B }", "export enum A { B }",
    "const enum A { B }", "class A {}", "abstract class A {}", "export default class {}",
    "function f() {}", "export function f(): void {}", "import './setup'", "import a from 'a'",
    "import { type A } from 'a'", "import { A } from 'a'", "import type from 'a'",
    "import type, { b } from 'a'", "export { x }", "export { x } from 'a'", "export * from 'a'",
    "export default 1", "namespace N { const a = 1 }", "namespace N { type A = 1 }",
    "module N { run() }", "'use client'", "run()", "@Seal() class A {}",
    "type = 3", "type\nA = 3", "interface\nA\n{ run() }", "declare\nconst a = run()",
    "declare(a)", "import.meta.url", "import('a')",
]


class TestNotClaimed:
    @pytest.mark.parametrize("text", LIVE)
    def test_what_runs_is_not_called_inert(self, tmp_path, text):
        assert answer(tmp_path, text) is None

    @pytest.mark.parametrize("text", LIVE)
    @pytest.mark.parametrize("before", [
        "type A = B\n", "type A = B; ", "type A = { b: 1 }\n", "type A = Map<B>\n",
        "type A = () => void\n", "interface A { b: 1 }\n", "import type A from 'a'\n",
        "export type { A }\n", "declare const a: string\n", "declare function f(): void\n",
        "declare module 'a'\n", "declare module 'a' {}\n", "declare class A {}\n",
        "type A = `a${B}c`\n", "type A = `a\nb`\n", "type A = 'b' // c\n", "type A = B /*\n*/ ",
    ])
    def test_it_is_seen_after_a_statement_that_is_inert(self, tmp_path, before, text):
        """Most of these end without a semicolon, where a careless reader
        would take the next line for more of the type."""
        assert answer(tmp_path, before + text) is None

    @pytest.mark.parametrize("after", ["(run())", "[0].run()", "<T>run()", "`${run()}`", "/a/.test(b)"])
    def test_a_line_that_starts_oddly_is_not_taken_for_more_of_the_type(self, tmp_path, after):
        assert answer(tmp_path, f"type A = B\n{after}\n") is None

    @pytest.mark.parametrize("text", [
        "type A = 'b", "type A = `b", "interface A { b: 1", "type A = { b: 1 ]", "/* type A = 1",
        "type A = B }", "type A =", "type", "type A", "import type", "import type A",
        "import type { A }", "import type { A } from a", "export", "export type *",
        "export type * as", "declare", "declare const", "declare class A", "declare global",
        "declare namespace A", "interface A", "interface A extends B; { run() }",
        "interface A<T = (run)> { b: 1 }",
        "type A = B\u2028run()",
    ])
    def test_a_file_it_cannot_read_to_the_end(self, tmp_path, text):
        assert answer(tmp_path, text) is None

    def test_markup_that_swallows_code_is_not_called_inert(self, tmp_path):
        """In a ``.tsx`` file the lexer takes a generic function type for an
        element, up to anything that looks like its end."""
        text = "type A = <T>(x: T) => void\nexport const live = 1\n// </T>\n"
        assert answer(tmp_path, text, "a.tsx") is None
        assert answer(tmp_path, "type A = <T>(x: T) => void\n") is False

    def test_only_typescript_is_answered(self, tmp_path):
        assert answer(tmp_path, "", "a.js") is None
        assert answer(tmp_path, "", "a.py") is None

    def test_a_file_that_is_not_there_or_not_text(self, tmp_path):
        assert NODE.carries_executable_code(tmp_path / "gone.ts") is None
        (tmp_path / "bad.ts").write_bytes(b"\xff\xfe\x00")
        assert NODE.carries_executable_code(tmp_path / "bad.ts") is None


class TestThroughTheFloor:
    """The made-up "Website" changes a measured file and one of types."""

    def verdict(self, make_manifest, tmp_path, types: str):
        root = tmp_path / "website"
        (root / "src").mkdir(parents=True)
        (root / "src/cart.ts").write_text("export const one = () => 1\n", encoding="utf-8")
        (root / "src/types.ts").write_text(types, encoding="utf-8")
        manifest = make_manifest({
            "version": 1,
            "project": {"name": "Website", "ecosystems": ["node"]},
            "methodology": {"gates": {"coverage_min": 85, "coverage_scope": "touched"}},
        }, root)
        [evaluated] = evaluate(["coverage.meets_floor"], RuleContext(
            manifest=manifest, cwd=root,
            session={"id": "s1", "files": ["src/cart.ts", "src/types.ts"], "base": ""},
            pipeline={"evidence": {"coverage": {f"{root}/src/cart.ts": 90.0}}},
        ))
        return evaluated.verdict

    def test_a_changed_file_of_types_owes_no_row_and_is_named(self, make_manifest, tmp_path):
        verdict = self.verdict(make_manifest, tmp_path, TYPES)
        assert verdict.ok, verdict.message
        assert "src/types.ts (no executable lines to measure)" in verdict.detail

    def test_one_line_that_runs_owes_the_row_again(self, make_manifest, tmp_path):
        verdict = self.verdict(make_manifest, tmp_path, TYPES + "export const live = 1\n")
        assert not verdict.ok
        assert "no coverage row" in verdict.message and "src/types.ts" in verdict.detail
