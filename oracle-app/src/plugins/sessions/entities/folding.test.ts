import { describe, expect, it } from "vitest";
import { type Happened, OPEN, type Open, folded } from "./folding";

const BOTH: Open = { head: true, foot: true };
const HEAD: Open = { head: true, foot: false };
const FOOT: Open = { head: false, foot: true };
const NONE: Open = { head: false, foot: false };
const read = (by: number): Happened => ({ kind: "read", by });
const [top, bottom]: Happened[] = [{ kind: "head" }, { kind: "foot" }];

describe("what of the head and the foot is open", () => {
  it("is both when the screen opens", () => expect(OPEN).toEqual(BOTH));
  // Every state, everything that can happen, and whether the foot is held open.
  it.each<[string, Open, Happened, Open, Open]>([
    ["a little scrolling folds nothing", BOTH, read(23), BOTH, BOTH],
    ["reading folds both", BOTH, read(24), NONE, FOOT],
    ["reading folds the head that was opened", HEAD, read(24), NONE, NONE],
    ["reading folds the foot that was opened", FOOT, read(300), NONE, FOOT],
    ["reading on opens nothing", NONE, read(3000), NONE, NONE],
    ["a tap above opens the head alone", NONE, top!, HEAD, HEAD],
    ["a tap below opens the foot alone", NONE, bottom!, FOOT, FOOT],
    ["a tap above folds the foot that was opened", FOOT, top!, HEAD, BOTH],
    ["a tap below folds the head that was opened", HEAD, bottom!, FOOT, FOOT],
    ["both stay open for a tap on neither", BOTH, read(0), BOTH, BOTH],
  ])("%s", (_name, open, happened, free, held) => {
    expect(folded(open, happened, false)).toEqual(free);
    expect(folded(open, happened, true)).toEqual(held);
  });
  it("is the same value where nothing changed, so nothing is drawn again", () => {
    expect(folded(NONE, read(500), false)).toBe(NONE);
    expect(folded(BOTH, read(3), false)).toBe(BOTH);
  });
});
