import { describe, expect, it } from "vitest";
import { type Block, type Span, blocksOf } from "./said";

/** The tree as short text, so that a test shows its shape. */
const shape = (blocks: readonly Block[]): unknown =>
  blocks.map((block) => {
    if (block.kind === "code") return { code: block.text };
    if (block.kind === "list") return { [block.ordered ? `from ${block.from}` : "list"]: block.items.map(({ spans, under }) => (under.length === 0 ? line(spans) : [line(spans), shape(under)])) };
    return { [block.kind]: line(block.spans) };
  });
const line = (spans: readonly Span[]): string =>
  spans.map((span) => (span.kind === "bold" ? `<b>${line(span.spans)}</b>` : span.kind === "code" ? `<c>${span.text}</c>` : span.text)).join("");
const read = (text: string) => shape(blocksOf(text));

describe("an agent's reply as a tree", () => {
  it("has paragraphs, with the lines as they were written", () => {
    expect(read("One.\nStill one.\n\n\nTwo.")).toEqual([{ paragraph: "One.\nStill one." }, { paragraph: "Two." }]);
    expect([read(""), read(" \n\n")]).toEqual([[], []]);
    expect(read("One.\r\n\r\nTwo.")).toEqual([{ paragraph: "One." }, { paragraph: "Two." }]);
  });
  it("has headings, whatever their size", () => {
    expect(read("# What I did\nThe export.\n### Next ###\n#nothing")).toEqual([{ heading: "What I did" }, { paragraph: "The export." }, { heading: "Next" }, { paragraph: "#nothing" }]);
  });
  it("has lists, one under another, and what goes on in the next line", () => {
    expect(read("Done:\n- the name\n  is short\n- the date\n  1. in the file\n  2. in the name\n- **last**")).toEqual([
      { paragraph: "Done:" },
      { list: ["the name\nis short", ["the date", [{ "from 1": ["in the file", "in the name"] }]], "<b>last</b>"] },
    ]);
    expect(read("3. three\n4) four\n\n5. five\n* a star")).toEqual([{ "from 3": ["three", "four", "five"] }, { list: ["a star"] }]);
    expect(read("- one\n\nafter it")).toEqual([{ list: ["one"] }, { paragraph: "after it" }]);
    expect(read("-no item\n1.no item")).toEqual([{ paragraph: "-no item\n1.no item" }]);
  });
  it("has code as it stands, closed or not", () => {
    expect(read("So:\n```ts\nconst a = \"**b**\";\n\n- c\n```\nThen.")).toEqual([{ paragraph: "So:" }, { code: "const a = \"**b**\";\n\n- c" }, { paragraph: "Then." }]);
    expect(read("```\nopen")).toEqual([{ code: "open" }]);
    expect(read("~~~\n```\n~~~")).toEqual([{ code: "```" }]);
  });
  it("has bold and code in a line, and a link as its text", () => {
    expect(read("**Three** tests in `a_b.py`, all red: [the run](https://example.org/x).")).toEqual([{ paragraph: "<b>Three</b> tests in <c>a_b.py</c>, all red: the run." }]);
    expect(read("**see `a.py`** and [`b.py`](b.py)")).toEqual([{ paragraph: "<b>see <c>a.py</c></b> and <c>b.py</c>" }]);
  });
  it.each([
    "<b>x</b> <img src=x onerror=alert(1)> &amp; <script>",
    "*slanted*, a * b ** c, 2**3, __init__, __so it is__, snake_case_name",
    "[half](", "[nothing]", "![a picture]", "``", "**", "> a quotation\n> of two", "| a | b |\n| - | - |",
    "[x](javascript:alert(1) more", "שלום ‮abc",
  ])("shows anything else as it is written: %s", (text) => {
    const [only, ...more] = blocksOf(text);
    expect([only, more]).toEqual([{ kind: "paragraph", spans: [{ kind: "text", text }] }, []]);
  });
  it("is quick with a text that is made to be slow", () => {
    const began = performance.now();
    for (const bad of ["**a ", "[", "[a](", "`", "- ", "  - x\n", "#", "__a", "[a](b "]) blocksOf(bad.repeat(20_000 / bad.length));
    expect(performance.now() - began).toBeLessThan(1500);
  });
});
