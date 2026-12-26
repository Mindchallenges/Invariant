import { describe, expect, it } from "vitest";
import { PLANS, SETTINGS, TASKS } from "../tests/a-mac";
import { hoursOf, isTouched, isWhole, pickedOf, severalOf, spanOf, standingOf } from "./draft";
import { keptOf, textOf } from "./kept";
import { hasNow, isAnother } from "./picked";
import { pressOf } from "./press";

describe("a draft", () => {
  it("begins with how the setting stands", () => {
    expect(standingOf(SETTINGS.cap)).toEqual({ value: "6", everywhere: false });
    expect(standingOf(SETTINGS.hours).value).toBeNull();
    // What holds with nothing set is ticked, though nothing is typed.
    expect(standingOf(SETTINGS.never).value).toBe("haiku");
  });
  it("is touched once it is another value, or for every project", () => {
    expect(isTouched({ value: "6", everywhere: false }, SETTINGS.cap)).toBe(false);
    expect(isTouched({ value: "7", everywhere: false }, SETTINGS.cap)).toBe(true);
    expect(isTouched({ value: "6", everywhere: true }, SETTINGS.cap)).toBe(true);
  });
  it("has several choices in the setting's order, whatever order they were ticked in", () => {
    const { choices } = SETTINGS.private;
    expect(severalOf(choices, ["tokens", "emails"])).toBe("emails, tokens");
    expect(pickedOf("emails, tokens")).toEqual(["emails", "tokens"]);
    expect([pickedOf(""), pickedOf(null)]).toEqual([[], []]);
  });
  it("is no question for the Mac while a field is empty or a span half picked", () => {
    const whole = (value: string | null, setting: keyof typeof SETTINGS) =>
      isWhole({ value, everywhere: false }, SETTINGS[setting]);
    expect([whole("", "cap"), whole(" ", "command"), whole(null, "cap"), whole("4", "cap")]).toEqual([false, false, true, true]);
    expect([whole("", "allow"), whole("", "never")]).toEqual([true, true]);
    expect([whole("8-", "hours"), whole("-", "hours"), whole("8-20", "hours")]).toEqual([false, false, true]);
  });
  it("has its hours apart and together", () => {
    expect([hoursOf("8-20"), hoursOf("8-"), hoursOf(null)]).toEqual([
      { from: "8", to: "20" },
      { from: "8", to: "" },
      { from: "", to: "" },
    ]);
    expect(spanOf({ from: "8", to: "20" })).toBe("8-20");
  });
});

describe("what is picked for a task", () => {
  const nothing = { model: null, effort: null };
  it("begins with what the task has of its own", () => {
    expect(hasNow(TASKS.free)).toEqual(nothing);
    expect(hasNow(TASKS.own)).toEqual({ model: "fable", effort: "low" });
    // There is nothing to pick from any more.
    expect(hasNow(TASKS["under-way"])).toEqual(nothing);
  });
  it("is another one once either list says something else", () => {
    expect(isAnother(nothing, TASKS.free)).toBe(false);
    expect(isAnother({ ...nothing, model: "fable" }, TASKS.free)).toBe(true);
    expect(isAnother({ ...nothing, effort: "low" }, TASKS.free)).toBe(true);
  });
});

describe("what is kept over a reload", () => {
  const kept = { of: "a", draft: { value: "4", everywhere: false }, run: null };
  it("is found again for the same one alone", () => {
    expect(keptOf(textOf(kept), "a")).toEqual(kept);
    expect([keptOf(textOf(kept), "b"), keptOf(null, "a"), keptOf("{", "a")]).toEqual([null, null, null]);
  });
});

describe("what may be pressed", () => {
  it("follows the plan, and what this browser can do", () => {
    expect(pressOf(null, false, true)).toBe("nothing");
    expect(pressOf(null, true, true)).toBe("wait");
    expect(pressOf(PLANS["cap-word"], false, true)).toBe("nothing");
    expect(pressOf(PLANS["cap-4"], false, false)).toBe("save");
    expect(pressOf(PLANS["route-none"], false, true)).toBe("sign");
    expect(pressOf(PLANS["route-none"], false, false)).toBe("at-the-mac");
    expect(pressOf(PLANS["route-plain"], false, true)).toBe("at-the-mac");
  });
});
