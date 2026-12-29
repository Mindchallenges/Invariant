import { describe, expect, it, onTestFinished, vi } from "vitest";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import { KEPT } from "../entities/last";
import type { Route } from "../entities/route";
import { createTelling, happened } from "./deeds";
import { createMemory } from "./memory";
import { createHearing } from "./shut";
import type { Asked, Sender } from "./ports";

const getLines: Route<null, string> = { method: "GET", path: "/api/v1/lines" };
const getLine: Route<null, string> = { method: "GET", path: "/api/v1/line" };
const postNote: Route<null, string> = { method: "POST", path: "/api/v1/note" };

const refused = (status: number): Answer<never> => failed({ kind: "refused", says: "No.", status });

/** A Mac whose answers a test writes down, or holds back, and the memory in front of it. */
function make(says: string | null = "one") {
  const clock = createHandClock();
  const mac: { says: () => Promise<Answer<string>> | Answer<string> } = { says: () => (says === null ? failed({ kind: "unreached" }) : answered(says)) };
  const plain = { read: vi.fn(async (_route: Pick<Route<null, unknown>, "path">, _asked?: Asked) => (await mac.says()) as Answer<never>) };
  const memory = createMemory(plain, clock);
  const lines = memory.again(getLines);
  return { clock, mac, plain, memory, lines, last: () => lines.last()?.data ?? null };
}

/** An answer that comes when the test lets it. */
function later() {
  let come: (answer: Answer<string>) => void = () => undefined;
  const says = () => new Promise<Answer<string>>((then) => (come = then));
  return { says, come: (answer: Answer<string>) => (come(answer), settled()) };
}

describe("the last answer", () => {
  it("is there once it was asked for again and again, with the time it is from", async () => {
    const { clock, mac, lines } = make();
    expect(lines.last()).toBeNull();
    mac.says = () => answered("one", 7);
    const asked = clock.now();
    expect(await lines.ask()).toEqual(answered("one", 7));
    await clock.pass(3000);
    expect(lines.last()).toEqual({ data: "one", readAt: asked - 7000 });
  });
  it("counts the way back: it is from when it was asked for", async () => {
    const { clock, mac, lines } = make();
    const slow = later();
    mac.says = slow.says;
    const asked = clock.now();
    void lines.ask();
    await clock.pass(4000);
    await slow.come(answered("one", 1));
    expect(lines.last()?.readAt).toBe(asked - 1000);
  });
  it("is not kept of what is only read", async () => {
    const { memory, plain, last } = make();
    expect(await memory.read(getLines)).toEqual(answered("one"));
    expect(plain.read).toHaveBeenCalledTimes(1);
    expect(last()).toBeNull();
  });
  it("is of its whole address, and of no other", async () => {
    const { memory } = make();
    const of = (project: string) => memory.again(getLine, { query: { project } });
    await of("billing").ask();
    expect(of("billing").last()?.data).toBe("one");
    expect([of("website").last(), memory.again(getLine).last(), memory.again(getLines, { query: { project: "billing" } }).last()]).toEqual([null, null, null]);
  });
  it("is drawn for ten minutes and no longer, also where the phone slept, and never from later than now", async () => {
    const { clock, lines, last } = make();
    await lines.ask();
    await clock.pass(KEPT.longest * 1000);
    expect(last()).toBe("one");
    await clock.pass(1000);
    expect(last()).toBeNull();
    expect(KEPT.longest).toBe(600);
    await lines.ask();
    const now = vi.spyOn(clock, "now").mockReturnValue(clock.now() - 5000);
    expect(last()).toBeNull();
    now.mockRestore();
  });
  it("is one of twenty: what was read longest ago goes first", async () => {
    const { memory } = make();
    const of = (n: number) => memory.again(getLine, { query: { project: String(n) } });
    expect(KEPT.most).toBe(20);
    for (let n = 0; n < KEPT.most; n += 1) await of(n).ask();
    await of(0).ask();
    await of(KEPT.most).ask();
    expect([0, 1, 2, KEPT.most].map((n) => of(n).last() !== null)).toEqual([true, false, true, true]);
  });
  it("is the newest one, also where an older one comes in late", async () => {
    const { clock, mac, lines, last } = make();
    const slow = later();
    mac.says = slow.says;
    void lines.ask();
    await clock.pass(2000);
    mac.says = () => answered("newer");
    await lines.ask();
    await slow.come(answered("older"));
    expect(last()).toBe("newer");
  });
});

describe("an answer from later than now", () => {
  it("wins over none that comes after the clock was set back, and is not called young once it has caught up", async () => {
    const { clock, mac, lines, last } = make("old");
    await lines.ask();
    let back = 300_000;
    const { now } = clock;
    vi.spyOn(clock, "now").mockImplementation(() => now() - back);
    await clock.pass(240_000);
    mac.says = () => answered("newer");
    await lines.ask();
    expect(last()).toBe("newer");
    await clock.pass(65_000);
    expect(last()).toBe("newer");
    // Asked for once while it is from later than now, it is gone for good.
    back = 600_000;
    expect(last()).toBeNull();
    back = 0;
    expect(last()).toBeNull();
  });
});

describe("a text that is too old", () => {
  /** What the memory holds, as far as a test can see it: the garbage collector is not asked. */
  const holds = () => {
    const seen: string[] = [];
    const { set, delete: gone } = Map.prototype;
    vi.spyOn(Map.prototype, "set").mockImplementation(function (this: Map<unknown, unknown>, key, value) {
      if (typeof key === "string" && key.startsWith("/api/")) seen.push(key);
      return set.call(this, key, value);
    });
    vi.spyOn(Map.prototype, "delete").mockImplementation(function (this: Map<unknown, unknown>, key) {
      const was = gone.call(this, key);
      if (was && typeof key === "string" && key.startsWith("/api/")) seen.splice(seen.indexOf(key), 1);
      return was;
    });
    onTestFinished(() => void vi.restoreAllMocks());
    return seen;
  };
  it("is gone from the memory after its ten minutes though nobody asks, and each in its own time", async () => {
    const seen = holds();
    const { clock, memory, lines, mac } = make();
    mac.says = () => answered("one", 60);
    await lines.ask();
    await clock.pass(100_000);
    mac.says = () => answered("two");
    await memory.again(getLine).ask();
    expect(seen).toEqual([getLines.path, getLine.path]);
    await clock.pass(440_000);
    expect(seen).toHaveLength(2);
    await clock.pass(1000);
    expect(seen).toEqual([getLine.path]);
    await clock.pass(160_000);
    expect(seen).toEqual([]);
  });
  it("is gone too where it was the only one there ever was", async () => {
    const seen = holds();
    const { clock, lines } = make();
    await lines.ask();
    expect(seen).toEqual([getLines.path]);
    await clock.pass(601_000);
    expect(seen).toEqual([]);
  });
  it("is waited for with one timer, however much is kept, and with none where nothing is", async () => {
    const { clock, memory } = make();
    const { after } = clock;
    const waits = new Set<object>();
    vi.spyOn(clock, "after").mockImplementation((milliseconds, then) => {
      const one = {};
      waits.add(one);
      const cancel = after(milliseconds, () => (waits.delete(one), then()));
      return () => (waits.delete(one), cancel());
    });
    for (let n = 0; n < 5; n += 1) await memory.again(getLine, { query: { project: String(n) } }).ask();
    expect(waits.size).toBe(1);
    await clock.pass(601_000);
    expect(waits.size).toBe(0);
  });
  it("goes as soon as the memory is asked for another, where the clock went on without its timers", async () => {
    const seen = holds();
    const { clock, memory, lines } = make();
    await lines.ask();
    const slept = clock.now() + 601_000;
    vi.spyOn(clock, "now").mockImplementation(() => slept);
    memory.again(getLine).last();
    expect(seen).toEqual([]);
  });
});

describe("a problem", () => {
  it("that is silence leaves the last answer, as old as it is", async () => {
    const { mac, lines, last } = make();
    await lines.ask();
    mac.says = () => failed({ kind: "unreached" });
    await lines.ask();
    expect(last()).toBe("one");
  });
  it.each([403, 404, 409, 503])("that is a refusal (%s) takes the answer it is about, and no other", async (status) => {
    const { mac, memory, lines, last } = make();
    const line = memory.again(getLine);
    await lines.ask();
    await line.ask();
    mac.says = () => refused(status);
    await lines.ask();
    expect([last(), line.last()?.data]).toEqual([null, "one"]);
  });
  it.each(["unpaired", "moved", "other-version"] as const)("that is %s takes all of them, whoever is told it", async (kind) => {
    const { mac, memory, lines, last } = make();
    const slow = later();
    await lines.ask();
    // One that is on its way was asked for while the device was still trusted.
    mac.says = slow.says;
    const line = memory.again(getLine);
    void line.ask();
    mac.says = () => failed({ kind });
    await memory.read(getLine);
    expect(last()).toBeNull();
    await slow.come(answered("two"));
    expect(line.last()).toBeNull();
  });
});

describe("something was done", () => {
  it("and nothing from before is there any more, nor what is on its way", async () => {
    const { mac, memory, lines, last } = make();
    await lines.ask();
    const slow = later();
    mac.says = slow.says;
    const line = memory.again(getLine);
    void line.ask();
    happened();
    expect(last()).toBeNull();
    await slow.come(answered("from before"));
    expect(line.last()).toBeNull();
    mac.says = () => answered("from after");
    await line.ask();
    expect(line.last()?.data).toBe("from after");
  });
  it("that changed one thing alone: only that goes", async () => {
    const { mac, memory, lines, last } = make();
    const line = memory.again(getLine);
    await line.ask();
    const slow = later();
    mac.says = slow.says;
    void lines.ask();
    happened([getLine]);
    await slow.come(answered("lines"));
    expect([last(), line.last()]).toEqual(["lines", null]);
    happened([]);
    expect(last()).toBe("lines");
  });
});

describe("a file", () => {
  const files = (answer: Answer<never>) => createHearing({ read: vi.fn(async () => answer) });
  it("that is told this device is not trusted empties the memory too, and any other answer leaves it", async () => {
    const { lines, last } = make();
    await lines.ask();
    const [gone, shutOut] = [refused(404), failed({ kind: "unpaired" })];
    expect(await files(gone).read(getLine as never)).toBe(gone);
    expect(last()).toBe("one");
    expect(await files(shutOut).read(getLine as never)).toBe(shutOut);
    expect(last()).toBeNull();
  });
});

describe("a sending", () => {
  const sending = (send: Sender["send"]) => createTelling({ send });

  it("empties the memory when it begins and when it has ended, whatever came of it", async () => {
    const { lines, last } = make();
    const slow = later();
    const sent = sending(slow.says as never).send(postNote, null);
    await lines.ask();
    // Asked for while it was on its way, so it may be from before.
    expect(last()).toBe("one");
    await slow.come(failed({ kind: "unreached" }));
    expect(await sent).toEqual(failed({ kind: "unreached" }));
    expect(last()).toBeNull();
    await lines.ask();
    void sending(slow.says as never).send(postNote, null);
    expect(last()).toBeNull();
  });
  it.each(["unpaired", "moved", "other-version"] as const)("that is told %s empties it whole, whatever it said that it changes", async (kind) => {
    for (const changes of [[], [getLine]]) {
      const { lines, last } = make();
      await lines.ask();
      expect(await sending(async () => failed({ kind })).send(postNote, null, { changes })).toEqual(failed({ kind }));
      expect(last()).toBeNull();
    }
  });
  it("that is refused, or gets no answer, empties what it said and no more", async () => {
    const { lines, last } = make();
    await lines.ask();
    for (const answer of [refused(409), failed({ kind: "unreached" })]) await sending(async () => answer).send(postNote, null, { changes: [] });
    expect(last()).toBe("one");
  });
  it("tells it also where the port throws", async () => {
    const { lines, last } = make();
    const thrown = sending(async () => {
      await lines.ask();
      throw new Error("no such part");
    }).send(postNote, null);
    await expect(thrown).rejects.toThrow("no such part");
    expect(last()).toBeNull();
  });
  it("says what it changes where that is less than everything, and hands it all on", async () => {
    const { memory, lines, last } = make();
    const line = memory.again(getLine);
    await lines.ask();
    await line.ask();
    const send = vi.fn(async () => answered("kept"));
    const body = null;
    expect(await sending(send as never).send(postNote, body, { changes: [getLine], most: 9 })).toEqual(answered("kept"));
    expect(send).toHaveBeenCalledWith(postNote, body, { changes: [getLine], most: 9 });
    expect([last(), line.last()]).toEqual(["one", null]);
    await sending(send as never).send(postNote, body, { changes: [] });
    expect(last()).toBe("one");
  });
});
