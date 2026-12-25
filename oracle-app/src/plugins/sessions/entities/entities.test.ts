import { expect, it } from "vitest";
import { FILE, FIX, PERMISSION, QUESTION, STOPPED, TASK } from "../tests/a-task";
import { leftOver, opensTalk, placed, wayIn } from "./task";
import { type Keeping, NOTHING, keepingOf, outcomeOf, textOf, textTo, textsOf, written } from "./told";

const RULE = STOPPED.rule;
const choice = (way: string, rule = RULE) => ({ rule, way });

it("keeps a text for each way past each rule, and none where nothing is left of it", () => {
  const typed = written(written(written([], choice("fix"), "a"), choice("file"), "b"), choice("fix", "other"), "c");
  expect(textsOf(typed, RULE)).toEqual({ fix: "a", file: "b" });
  expect(textTo(typed, choice("fix", "other"))).toBe("c");
  expect(written(typed, choice("fix"), "").map(({ text }) => text)).toEqual(["b", "c"]);
  expect(textTo(typed, choice("once"))).toBe("");
});

it("outlives a reload whole, and begins anew from what is not its own", () => {
  const told = { rule: RULE, way: "fix", title: FIX.title, of: "c", id: "s1" };
  const keeping: Keeping = { typed: [{ ...choice("fix"), text: "a" }], told };
  expect(keepingOf(textOf(keeping))).toEqual(keeping);
  expect(textOf(NOTHING)).toBeNull();
  for (const odd of [null, "{", "3", "{}", '{"typed":[{}],"told":null}', '{"typed":[],"told":{"id":3}}']) expect(keepingOf(odd)).toBe(NOTHING);
});

it("tells what a sending has come to", () => {
  const of = (state: Parameters<typeof outcomeOf>[0]["state"], again = false) => outcomeOf({ state, again });
  expect((["held", "queued", "due", "typed"] as const).map((state) => of(state))).toEqual(Array(4).fill("going"));
  expect([of("delivered"), of("cancelled"), of("refused", true), of("dropped"), of("not_confirmed")]).toEqual(["arrived", "back", "back", "stuck", "stuck"]);
});

it("finds a way only where its rule still stops the task and still has it", () => {
  const task = { stopped: [STOPPED, { ...STOPPED, rule: "bare", ways: null }] };
  expect(wayIn(task, choice("file"))).toBe(FILE);
  expect([wayIn(task, choice("gone")), wayIn(task, choice("file", "bare")), wayIn(TASK, choice("file"))]).toEqual([null, null, null]);
  const typed = [{ ...choice("file"), text: "a" }, { ...choice("gone"), text: "b" }];
  expect(leftOver(task, typed)).toEqual([typed[1]]);
  expect(leftOver(null, typed)).toEqual(typed);
});

it("knows which step leads to the conversation", () => {
  expect([PERMISSION, QUESTION, TASK.step, null].map(opensTalk)).toEqual([true, false, false, false]);
});

it("places each part by the one the task is at, or behind it where there is none", () => {
  const parts = TASK.far!.parts;
  expect(placed(parts).map(({ stands }) => stands)).toEqual(["behind", "behind", "here", "ahead"]);
  expect(placed(parts.slice(0, 2)).map(({ stands }) => stands)).toEqual(["behind", "behind"]);
  expect(placed([])).toEqual([]);
});
