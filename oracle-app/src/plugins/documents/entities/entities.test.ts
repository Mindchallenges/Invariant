import { describe, expect, it } from "vitest";
import { block, change, leaf, node, paragraph, part } from "../tests/a-library";
import { chaptersOf } from "./chapters";
import { type Shown, blocksOf } from "./marked";
import { holds, placeOf, trimmed } from "./parts";
import { type ToPlace, PLACING, boxAt, broken, placed } from "./placing";
import { isSaidIn, outside } from "./said";
import { beside, isSameText, nameOf, queryOf, whereOf } from "./where";

const at = { project: "/x/billing", page: "bill", need: null, place: "why", draft: null };

describe("where a page's address leads", () => {
  it("is read from a query and written as one, with nothing empty in it", () => {
    expect(whereOf({ project: "/x/billing", page: "bill", place: "why", other: "1" })).toEqual(at);
    expect(queryOf(at)).toEqual({ project: "/x/billing", page: "bill", place: "why" });
  });
  it("is nowhere without a project, or without a page and a need", () => {
    expect(whereOf({ page: "bill" })).toBeNull();
    expect(whereOf({ project: "a", place: "b" })).toBeNull();
    expect(whereOf({ project: "a", need: "D_1" })?.page).toBeNull();
  });
  it("keeps the draft from page to page, and knows the same text", () => {
    const draft = { ...at, draft: "s" };
    expect(beside(draft, "parts", "C_1", "C_1")).toEqual({ ...draft, page: "parts", place: "C_1", need: "C_1" });
    expect(isSameText(at, { ...at, place: null })).toBe(true);
    expect(isSameText(at, draft)).toBe(false);
    expect(nameOf(at)).not.toBe(nameOf(draft));
  });
});

describe("what a draft changed", () => {
  const said = (one: Shown): unknown => [one.node.text ?? one.node.kind, one.mark, one.ends, ...one.nodes.map(said)];
  const list = node("list", [node("item", "a"), node("item", "b"), node("item", "c")]);

  it("stands at the node its way leads to, and what is gone before it", () => {
    const changed = block(list, {
      changes: [change("new", [0]), change("new", [1]), change("gone", [2], node("item", "x")), change("gone", [3], node("item", "y"))],
    });
    expect(blocksOf(part(0, [changed]))[0]?.shown.map(said)).toEqual([
      ["list", null, false, ["a", "new", false], ["b", "new", true], ["x", "gone", true], ["c", null, false], ["y", "gone", true]],
    ]);
  });
  it("is one run over several blocks, with words under the last", () => {
    const blocks = blocksOf(
      part(0, [block(paragraph("a"), { changes: [change("new")] }), block(paragraph("b"), { changes: [change("new")] }), block(paragraph("c"))]),
    );
    expect(blocks.map(({ shown }) => shown.map(said))).toEqual([[["a", "new", false]], [["b", "new", true]], [["c", null, false]]]);
  });
  it("keeps what went before a block in that block, and what went last after all", () => {
    const blocks = blocksOf(
      part(0, [block(paragraph("a"), { changes: [change("gone", [], paragraph("z")), change("changed")] })], { ending: [paragraph("end")] }),
    );
    expect(blocks.map(({ number, shown }) => [number, shown.map(said)])).toEqual([
      [0, [["z", "gone", true], ["a", "changed", true]]],
      [1, [["end", "gone", true]]],
    ]);
  });
});

describe("the parts on the screen", () => {
  const parts = [
    part(3, [block(paragraph("a", { places: "one uno" })), block(paragraph("b"))]),
    part(4, [block(paragraph("c")), block(node("list", [node("item", "d", { places: "deep" })]))]),
  ];
  it("know the last place before where somebody reads", () => {
    const spot = { edition: "e", part: 4, block: 1, offset: 20 };
    expect(placeOf(parts, spot)).toBe("one");
    expect(placeOf(parts, { ...spot, part: 3, block: 0 })).toBe("one");
    expect(placeOf([part(0, [block(paragraph("a", { places: "one" }))])], { ...spot, part: 0, block: 0, offset: 0 })).toBeNull();
    expect(placeOf([part(4, [block(paragraph("c"))])], spot)).toBeNull();
  });
  it("hold a place by any of its names, as deep as it stands", () => {
    expect([holds(parts, "uno"), holds(parts, "deep"), holds(parts, "two")]).toEqual([true, true, false]);
  });
  it("are never more than a few: the farthest go", () => {
    const run = [1, 2, 3, 4, 5].map((number) => part(number, []));
    const left = (reading: number) => trimmed(run, reading, 3).map(({ number }) => number);
    expect(left(5)).toEqual([3, 4, 5]);
    expect(left(1)).toEqual([1, 2, 3]);
    expect(trimmed(run, 3)).toBe(run);
  });
});

it("puts a book's pages under their captions, in reading order", () => {
  const chapters = chaptersOf([leaf("index"), leaf("a", { part: "Design" }), leaf("b", { part: "Design" }), leaf("c", { part: "Rules" })]);
  expect(chapters.map(({ title, leaves }) => [title, leaves.length])).toEqual([[null, 1], ["Design", 2], ["Rules", 1]]);
});

it("opens only what a browser may", () => {
  expect(outside("https://example.org/a")).toBe("https://example.org/a");
  expect(outside("mailto:a@example.org")).toBe("mailto:a@example.org");
  for (const bad of ["javascript:alert(1)", "data:text/html,x", "//example.org", undefined]) expect(outside(bad)).toBeNull();
});

it("knows a need whose title the page has already", () => {
  expect(isSaidIn("ADR-038 — It reads a project’s bills", "It reads a project's bills")).toBe(true);
  expect(isSaidIn("The bills", "The dates")).toBe(false);
});

describe("placing a view", () => {
  const measure = (text: string) => text.length * 8;
  const parts = (count: number, group = "p") => Array.from({ length: count }, (_, at) => ({ id: `${group}${at}`, title: `Part ${at}` }));
  const asked = (width: number, ...counts: number[]): ToPlace => ({
    width,
    type: 15,
    measure,
    measureTitle: (text) => text.length * 9,
    subject: { id: "D", title: "This decision" },
    groups: counts.map((count, at) => ({ id: `g${at}`, title: `Group ${at}`, parts: parts(count, `g${at}p`) })),
  });

  it("breaks a text between words and inside long names, and stops at four lines", () => {
    expect(broken("The queue commands", 88, measure)).toEqual(["The queue", "commands"]);
    expect(broken("hosts/claude_code_launch", 96, measure)).toEqual(["hosts/", "claude_code_", "launch"]);
    expect(broken("abcdefghij", 40, measure)).toEqual(["abcde", "fghij"]);
    expect(broken("a b c d e f", 8, measure)).toEqual(["a", "b", "c", "d…"]);
  });
  it.each([
    ["a phone", 354, [28, 1]],
    ["a Mac", 720, [4, 3, 2]],
    ["one part", 354, [1]],
    ["groups to be opened", 354, [0, 0, 0, 0]],
  ] as const)("puts nothing over anything and nothing outside: %s", (_name, width, counts) => {
    const { groups, parts: boxes, subject, height } = placed(asked(width, ...counts));
    const apart = (row: readonly { x: number; y: number; width: number; height: number }[]) => {
      for (const [at, one] of row.entries()) {
        expect(one.x - one.width / 2).toBeGreaterThanOrEqual(0);
        expect(one.x + one.width / 2).toBeLessThanOrEqual(width + 0.01);
        expect(one.y + one.height / 2).toBeLessThanOrEqual(height + 0.01);
        expect(one.height).toBeGreaterThanOrEqual(PLACING.least);
        for (const other of row.slice(at + 1)) {
          const over =
            Math.abs(one.x - other.x) < (one.width + other.width) / 2 - 0.01 &&
            Math.abs(one.y - other.y) < (one.height + other.height) / 2 - 0.01;
          expect(over).toBe(false);
        }
      }
    };
    apart([subject, ...groups]);
    apart(boxes);
    expect(boxes).toHaveLength(counts.reduce((sum: number, one) => sum + one, 0));
  });
  it("puts groups beside each other where that makes it shorter", () => {
    const rows = (width: number, ...counts: number[]) => new Set(placed(asked(width, ...counts)).groups.map(({ y, height }) => y - height / 2)).size;
    expect(rows(720, 3, 3, 3)).toBe(1);
    expect(rows(354, 28, 1)).toBe(2);
  });
  it("draws one line a group, from the subject to its frame", () => {
    const { lines, groups, subject } = placed(asked(354, 28, 1));
    expect(lines).toHaveLength(2);
    for (const [at, line] of lines.entries()) {
      expect(line[0]).toEqual({ x: subject.x, y: subject.height });
      expect(line.at(-1)?.y).toBeCloseTo((groups[at]?.y ?? 0) - (groups[at]?.height ?? 0) / 2);
    }
  });
  it("tells what a finger means, and is the same every time", () => {
    const one = placed(asked(354, 3));
    const [first] = one.parts;
    expect(boxAt(one, { x: first?.x ?? 0, y: first?.y ?? 0 })).toBe("g0p0");
    expect(boxAt(one, { x: 0, y: 0 })).toBeNull();
    const folded = placed(asked(354, 0, 0));
    expect(boxAt(folded, { x: folded.groups[1]?.x ?? 0, y: folded.groups[1]?.y ?? 0 })).toBe("g1");
    expect(placed(asked(354, 3))).toEqual(one);
  });
});
