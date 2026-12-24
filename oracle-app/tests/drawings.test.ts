// @vitest-environment node
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import mermaid from "mermaid";
import { describe, expect, it } from "vitest";
import { filesUnder } from "../scripts/lib/files.mjs";
import { placesOf } from "../scripts/lib/places.mjs";
import { isTooLong } from "../src/entities/drawing";
import known from "./drawings-with-mistakes.json";

const docs = join(placesOf().repo, "docs");

/** Every `.. mermaid::` of a page, with the line it stands on. */
function drawingsOf(page: string): { at: string; source: string }[] {
  const lines = readFileSync(join(docs, page), "utf8").split("\n");
  const depth = (line: string) => line.length - line.trimStart().length;
  return lines.flatMap((line, at) => {
    if (!/^\s*\.\. mermaid::/.test(line)) return [];
    const after = lines.slice(at + 1);
    const end = after.findIndex((one) => one.trim() !== "" && depth(one) <= depth(line));
    const body = (end < 0 ? after : after.slice(0, end)).filter((one) => !/^\s*:[\w-]+:/.test(one));
    return [{ at: `${page}:${at + 1}`, source: body.map((one) => one.trim()).join("\n").trim() }];
  });
}

const markOf = (source: string) => createHash("sha256").update(source).digest("hex").slice(0, 12);

/**
 * The reason a version is shipped is that it draws what this repository has
 * (ADR-045 I21). What fails here fails in 11.12.1 too, which the documents' own
 * pages use: the text has a mistake (BUG_208). The list may only get shorter.
 */
describe("the drawings of this repository", () => {
  const drawings = filesUnder(docs, (path: string) => path === "_build")
    .filter((path: string) => path.endsWith(".rst"))
    .flatMap(drawingsOf);

  it("are drawn, but for the ones known to have a mistake", { timeout: 120_000 }, async () => {
    expect(drawings.length).toBeGreaterThan(100);
    const failed: string[] = [];
    for (const [number, { at, source }] of drawings.entries()) {
      const drawn = !isTooLong(source) && (await mermaid.render(`d${number}`, source).then(() => true, () => false));
      if (!drawn && !known.includes(markOf(source))) failed.push(`${at} (${markOf(source)})`);
    }
    expect(failed).toEqual([]);
  });

  it("are the ones the list still speaks of", () => {
    const marks = new Set(drawings.map(({ source }) => markOf(source)));
    expect(known.filter((mark) => !marks.has(mark))).toEqual([]);
  });
});
