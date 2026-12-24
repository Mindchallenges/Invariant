import { expect, it } from "vitest";
import { WORDS, wordsOfNotSigned, wordsOfWhy } from "./words";

it("says why something was not signed, and what comes next", () => {
  expect(wordsOfNotSigned({ kind: "failed" })).toContain("could not be used");
  expect(wordsOfNotSigned({ kind: "unavailable" })).toBe(WORDS.noPasskeys);
  expect(wordsOfNotSigned({ kind: "unreached" })).toBe(WORDS.unsure);
  expect(wordsOfNotSigned({ kind: "refused", says: "It is over.", status: 409 })).toBe("It is over.");
});
it("says the engine's own words where it gave some", () => {
  expect(wordsOfWhy({ kind: "not-done", says: "It was too late." })).toBe("It was too late.");
  expect(wordsOfWhy({ kind: "unpaired" })).toContain("not trusted any more");
  expect(WORDS.notChanged("Website", null)).toBe("Not changed in Website.");
});
it("calls both ends of a day midnight", () => {
  expect([0, 9, 24].map(WORDS.hour)).toEqual(["midnight", "9 o’clock", "midnight"]);
});
