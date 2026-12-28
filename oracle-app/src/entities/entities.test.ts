import { describe, expect, it } from "vitest";
import { answered, failed } from "./answer";
import { opened } from "./envelope";
import { leadOf } from "./follows";
import { UNREAD, after, freshnessOf, pauseAfter } from "./poll";
import { addressOf } from "./route";

describe("the poll's state", () => {
  it("keeps the last good data through failures, and forgets them with the next answer", () => {
    const good = after(UNREAD, answered("lines"), 1000);
    const bad = after(after(good, failed({ kind: "unreached" }), 2000), failed({ kind: "unpaired" }), 3000);
    expect(bad).toEqual({ data: "lines", readAt: 1000, failures: 2, problem: { kind: "unpaired" } });
    expect(after(bad, answered("new"), 4000)).toEqual({ data: "new", readAt: 4000, failures: 0, problem: null });
  });
  it("is as old as the Mac's own read, by the seconds the answer says, and not by when it came", () => {
    expect(after(UNREAD, answered("lines", 4.5), 10_000).readAt).toBe(5500);
    expect(answered("lines", 0)).toEqual({ ok: true, data: "lines", age: 0 });
    expect(answered("lines", null)).toEqual({ ok: true, data: "lines" });
  });
  it("waits longer after each failure, and never longer than a minute", () => {
    expect([0, 1, 2, 3, 4, 50].map(pauseAfter)).toEqual([5, 10, 20, 40, 60, 60]);
  });
  it("is stale after three intervals, as today's page has it", () => {
    const read = after(UNREAD, answered(1), 0);
    expect(freshnessOf(UNREAD, 9)).toEqual({ kind: "never" });
    expect(freshnessOf(read, 15_000)).toEqual({ kind: "live", seconds: 15 });
    expect(freshnessOf(read, 15_600)).toEqual({ kind: "stale", seconds: 16 });
  });
  it("is never younger than now", () => {
    expect(freshnessOf(after(UNREAD, answered(1), 5000), 4000)).toEqual({ kind: "live", seconds: 0 });
  });
});

describe("the envelope", () => {
  const origin = { api: 1, build: "b", boot: "t" };
  it("says how old the read is, and null where the Mac says nothing of it that is an age", () => {
    const ages = [3.5, null, undefined, "3", -1].map((age) => opened({ ...origin, data: 1, age }));
    expect(ages).toEqual([3.5, null, null, null, null].map((age) => ({ ...origin, data: 1, age })));
  });
  it("is opened with its data or its error", () => {
    expect(opened({ ...origin, data: null })).toEqual({ ...origin, data: null, age: null });
    expect(opened({ ...origin, error: "No." })).toEqual({ ...origin, error: "No." });
  });
  it("is none where anything is missing", () => {
    for (const raw of [null, "text", {}, { ...origin }, { ...origin, api: "1", data: 1 }]) {
      expect(opened(raw)).toBeNull();
    }
  });
});

describe("an address", () => {
  it("has its parts and its query, escaped", () => {
    const route = { method: "GET", path: "/api/v1/lines/<project>" } as const;
    expect(addressOf(route, { project: "a/b" }, { q: "x y" })).toBe("/api/v1/lines/a%2Fb?q=x+y");
    expect(() => addressOf(route)).toThrow("project");
  });
});

describe("what follows from a choice", () => {
  it("has its first sentence apart, or is one", () => {
    expect(leadOf("Permanent. Each change is asked about once. Then never.")).toEqual({
      lead: "Permanent.",
      rest: " Each change is asked about once. Then never.",
    });
    expect(leadOf("Stays until somebody takes it out; then the rule asks again.").rest).toBe("");
    expect(leadOf("No end")).toEqual({ lead: "No end", rest: "" });
  });
});
