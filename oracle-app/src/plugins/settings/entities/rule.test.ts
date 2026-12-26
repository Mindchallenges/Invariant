import { describe, expect, it } from "vitest";
import { EMPTY, isFilled, isUntouched, movedOf, planningOf } from "./rule";

const NOTHING = { path: null, mark: null, level: null, title: null, asks: null, places: null };
const why = { ...EMPTY, reason: "It is generated." };
const of = { project: "/made/up/billing", rule: "code.small-files" };

describe("what is filled in on a rule's sheet", () => {
  it("is nothing before a letter is typed", () => {
    expect(isUntouched(EMPTY)).toBe(true);
    expect(isUntouched(why)).toBe(false);
  });
  it("is whole for a pass once the file and the reason are there, and the line where it is for one", () => {
    expect(isFilled("pass", { ...why, path: " " })).toBe(false);
    expect(isFilled("pass", { ...EMPTY, path: "a.py" })).toBe(false);
    expect(isFilled("pass", { ...why, path: "a.py" })).toBe(true);
    expect(isFilled("pass", { ...why, path: "a.py", line: true })).toBe(false);
    expect(isFilled("pass", { ...why, path: "a.py", line: true, mark: "m1" })).toBe(true);
  });
  it("is whole for each other act by its own fields", () => {
    expect([isFilled("hold", why), isFilled("hold", { ...why, level: "warn" })]).toEqual([false, true]);
    expect([isFilled("remove", EMPTY), isFilled("remove", why)]).toEqual([false, true]);
    // One of the two is enough, and an emptied field is not a new text.
    expect([why, { ...why, asks: "New." }, { ...why, places: "src/**" }, { ...why, asks: " " }, { ...why, asks: "New.", places: "" }].map((one) => isFilled("words", one))).toEqual([false, true, true, false, false]);
    const added = { ...why, title: "Money is whole", asks: "Cents.", places: "src/**", level: "warn" as const };
    expect(isFilled("add", added)).toBe(true);
    expect((["title", "asks", "places", "level", "reason"] as const).map((one) => isFilled("add", { ...added, [one]: EMPTY[one] }))).toEqual([false, false, false, false, false]);
  });
  it("is sent with its own act's fields alone", () => {
    const all = { ...why, path: " a.py ", mark: "m1", level: "off" as const, title: "T", asks: "A", places: "src/**" };
    const sent = { project: of.project, rule: of.rule, reason: "It is generated." };
    expect(planningOf(of, "pass", all)).toEqual({ ...NOTHING, ...sent, act: "pass", path: "a.py" });
    expect(planningOf(of, "pass", { ...all, line: true })).toMatchObject({ mark: "m1" });
    expect(planningOf(of, "hold", all)).toEqual({ ...NOTHING, ...sent, act: "hold", level: "off" });
    expect(planningOf(of, "words", { ...all, places: null })).toEqual({ ...NOTHING, ...sent, act: "words", asks: "A" });
    expect(planningOf(of, "remove", all)).toEqual({ ...NOTHING, ...sent, act: "remove" });
    expect(planningOf({ ...of, rule: null }, "add", all)).toEqual({ ...NOTHING, ...sent, rule: null, act: "add", title: "T", asks: "A", places: "src/**", level: "off" });
  });
});

describe("where it holds, as it is typed", () => {
  it("says what goes and what comes", () => {
    expect(movedOf(["src/**", "docs/old/**"], "src/**, src/new/**,")).toEqual({ gone: ["docs/old/**"], come: ["src/new/**"] });
    expect(movedOf(["src/**"], " src/** ")).toEqual({ gone: [], come: [] });
  });
});
