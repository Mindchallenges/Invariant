import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { placesOf } from "../scripts/lib/places.mjs";
import { folderOf, installedIn } from "../scripts/registry.mjs";

/** The words the app left behind (ADR-045 ruling 37). Ids keep the engine's names. */
const OLD =
  /\b(?:sessions?|queue[sd]?|claude|windows?|running|working|held up|can never start|waits? for you|offers?|proposals?|kinds? of work|coding rules?|exceptions?|reviews?|verdicts?|judge?ments?|overturn\w*|allowances?|paired|phones?)\b/i;

const src = join(import.meta.dirname, "../src");

const files = readdirSync(src, { recursive: true, encoding: "utf8" })
  .filter((path) => /(^|\/)ui\/words\.ts$/.test(path))
  .sort();

/** Every text of a file that a person may read: one bare word in small letters is an id. */
function texts(path: string): string[] {
  const code = readFileSync(join(src, path), "utf8")
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/^import .*$/gm, "");
  return [...code.matchAll(/"([^"\n]*)"|`([^`]*)`/g)]
    .map(([, plain, filled]) => plain ?? filled ?? "")
    .filter((text) => !/^[a-z-]*$/.test(text));
}

describe("the app's own words", () => {
  it("are found in every feature that has some", () => {
    // Asked of the registry: the app is tested with a feature taken out, too.
    const features = installedIn(placesOf()).map((id) => `plugins/${folderOf(id)}/ui/words.ts`);
    expect(files).toEqual([...features, "ui/words.ts"].sort());
  });
  it.each(files)("hold no old word: %s", (path) => {
    const said = texts(path);
    expect(said.length).toBeGreaterThan(0);
    expect(said.filter((text) => OLD.test(text))).toEqual([]);
  });
});
