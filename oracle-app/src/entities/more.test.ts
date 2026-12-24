import { describe, expect, it } from "vitest";
import { agoOf } from "./ago";
import { DRAWING, isTooLong, saidBy } from "./drawing";

describe("how long ago", () => {
  const now = 1_000_000_000;
  const before = (seconds: number) => agoOf(now / 1000 - seconds, now);
  it("is told in the one unit a reader would use", () => {
    expect([59, 60, 3599, 3600, 86_399, 86_400, 200_000].map(before)).toEqual([
      { count: 0, unit: "now" },
      { count: 1, unit: "minute" },
      { count: 59, unit: "minute" },
      { count: 1, unit: "hour" },
      { count: 23, unit: "hour" },
      { count: 1, unit: "day" },
      { count: 2, unit: "day" },
    ]);
  });
  it("is never in the future, whatever the two clocks say", () => {
    expect(before(-500)).toEqual({ count: 0, unit: "now" });
  });
});

describe("a drawing's frame", () => {
  it("is believed two numbers, between two bounds", () => {
    expect(saidBy({ width: 300.4, height: 200 })).toEqual({ width: 300, height: 200 });
    expect(saidBy({ width: 1, height: 9e9, more: "x" })).toEqual({ width: 40, height: 4000 });
    for (const said of [null, "text", {}, { failed: true }, { width: "1", height: 2 }, { width: NaN, height: 2 }]) {
      expect(saidBy(said)).toBe("unreadable");
    }
  });
  it("is not asked for more than it may draw", () => {
    expect(isTooLong("a".repeat(DRAWING.letters))).toBe(false);
    expect(isTooLong("a".repeat(DRAWING.letters + 1))).toBe(true);
    expect(isTooLong("a\n".repeat(DRAWING.lines - 1))).toBe(false);
    expect(isTooLong("a\n".repeat(DRAWING.lines))).toBe(true);
  });
});
