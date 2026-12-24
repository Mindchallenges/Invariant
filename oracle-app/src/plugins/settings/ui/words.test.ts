import { expect, it } from "vitest";
import { WORDS, wordsOfWhy } from "./words";

it("says the engine's own words where it gave some", () => {
  expect(wordsOfWhy({ kind: "not-done", says: "It was too late." })).toBe("It was too late.");
  expect(wordsOfWhy({ kind: "unpaired" })).toContain("not trusted any more");
  expect(WORDS.notChanged("Website", null)).toBe("Not changed in Website.");
});
it("calls both ends of a day midnight", () => {
  expect([0, 9, 24].map(WORDS.hour)).toEqual(["midnight", "9 o’clock", "midnight"]);
});
