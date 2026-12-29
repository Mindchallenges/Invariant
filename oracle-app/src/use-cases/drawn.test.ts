import { afterEach, describe, expect, it, vi } from "vitest";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import type { Route } from "../entities/route";
import { createAgeing, createOlder } from "./ageing";
import { happened } from "./deeds";
import { createMemory } from "./memory";
import { type Poll, createPoll } from "./poll";
import { heard } from "./shut";

/** A screen that is opened again: what its poll is drawn from before and after the Mac answers. */

const getLines: Route<null, string> = { method: "GET", path: "/api/v1/lines" };
const getOther: Route<null, string> = { method: "GET", path: "/api/v1/other" };
const running: Poll<unknown>[] = [];
afterEach(() => {
  for (const one of running.splice(0)) one.stop();
});

async function make() {
  const clock = createHandClock();
  const mac: { says: () => Promise<Answer<string>> | Answer<string> } = { says: () => answered("before", 4) };
  let asked = 0;
  const read = async () => ((asked += 1), (await mac.says()) as Answer<never>);
  const memory = createMemory({ read }, clock);
  const open = () => {
    const poll = createPoll(memory.again(getLines), clock);
    running.push(poll);
    return poll;
  };
  const first = open();
  first.start();
  await settled();
  first.stop();
  await clock.pass(20_000);
  const slow = { come: (_answer: Answer<string>) => settled() };
  mac.says = () => new Promise((then) => (slow.come = (answer) => (then(answer), settled())));
  return { clock, mac, memory, open, slow, asked: () => asked };
}

describe("a poll of what was read before", () => {
  it("begins with the last answer, before it has asked anything, and asks at once", async () => {
    const { clock, open, slow, asked } = await make();
    const poll = open();
    expect(poll.state()).toEqual({ data: "before", readAt: clock.now() - 24_000, failures: 0, problem: null });
    expect(asked()).toBe(1);
    poll.start();
    expect([asked(), poll.state().data]).toEqual([2, "before"]);
    await slow.come(answered("after", 1));
    expect(poll.state()).toEqual({ data: "after", readAt: clock.now() - 1000, failures: 0, problem: null });
  });
  it("counts in the page's age from its start, by the time it is from", async () => {
    const { clock, open, slow } = await make();
    const own = createPoll(async () => answered("meta"), clock);
    running.push(own);
    own.start();
    await settled();
    const ageing = createAgeing(own);
    const age = () => (clock.now() - (ageing.state().readAt ?? 0)) / 1000;
    const changed = vi.fn();
    ageing.watch(changed);
    const poll = open();
    poll.start();
    expect([age(), changed.mock.calls.length > 0]).toEqual([24, true]);
    await clock.pass(3000);
    expect(age()).toBe(27);
    await slow.come(answered("after", 2));
    expect(age()).toBe(5);
    poll.stop();
    expect(age()).toBeLessThan(5);
  });
  it("keeps it where nobody answers, and says so", async () => {
    const { clock, mac, open } = await make();
    mac.says = () => failed({ kind: "unreached" });
    const poll = open();
    poll.start();
    await settled();
    expect(poll.state()).toEqual({ data: "before", readAt: clock.now() - 24_000, failures: 1, problem: { kind: "unreached" } });
  });
  it.each([
    { kind: "unpaired" },
    { kind: "moved" },
    { kind: "other-version" },
    { kind: "refused", says: "It is gone.", status: 404 },
    { kind: "refused", says: "Not from here.", status: 403 },
  ] as const)("lets it go where it is answered $kind $status, also after a silence", async (problem) => {
    const { clock, mac, open } = await make();
    mac.says = () => failed({ kind: "unreached" });
    const poll = open();
    poll.start();
    await settled();
    mac.says = () => failed(problem);
    await clock.pass(10_000);
    expect(poll.state()).toEqual({ data: null, readAt: null, failures: 2, problem });
  });
  it.each(["unpaired", "moved", "other-version"] as const)("lets it go where another read is told %s, though its own gets no answer", async (kind) => {
    const { clock, mac, memory, open } = await make();
    mac.says = () => failed({ kind: "unreached" });
    const poll = open();
    poll.start();
    await settled();
    mac.says = () => failed({ kind });
    const other = memory.read(getOther);
    mac.says = () => failed({ kind: "unreached" });
    await other;
    expect(poll.state()).toEqual({ data: null, readAt: null, failures: 1, problem: { kind } });
    await clock.pass(30_000);
    expect(poll.state().data).toBeNull();
  });
  it("hears nothing of it any more once its screen is closed", async () => {
    const { mac, memory, open } = await make();
    const poll = open();
    poll.start();
    poll.stop();
    const told = vi.fn();
    poll.watch(told);
    mac.says = () => failed({ kind: "unpaired" });
    await memory.read(getOther);
    expect(told).not.toHaveBeenCalled();
  });
  it("keeps what the Mac said to it itself where another read is told so", async () => {
    const { mac, memory, open } = await make();
    mac.says = () => answered("after");
    const poll = open();
    poll.start();
    await settled();
    mac.says = () => failed({ kind: "unpaired" });
    await memory.read(getOther);
    expect(poll.state()).toMatchObject({ data: "after", problem: null });
  });
  it("keeps what the Mac said to this very screen, as it always did", async () => {
    const { clock, mac, open } = await make();
    mac.says = () => answered("after");
    const poll = open();
    poll.start();
    await settled();
    mac.says = () => failed({ kind: "unpaired" });
    await clock.pass(5000);
    expect(poll.state()).toMatchObject({ data: "after", problem: { kind: "unpaired" } });
  });
  it("draws nothing from before what was done", async () => {
    const { open } = await make();
    happened();
    expect(open().state().data).toBeNull();
  });
});

describe("a poll that is started again", () => {
  it("draws what may be drawn by then, and nothing else it had", async () => {
    const { clock, mac, open } = await make();
    mac.says = () => answered("after");
    const poll = open();
    poll.start();
    await settled();
    poll.stop();
    mac.says = () => new Promise(() => undefined);
    await clock.pass(2000);
    poll.start();
    expect(poll.state()).toMatchObject({ data: "after", readAt: clock.now() - 2000 });
    poll.stop();
    happened();
    poll.start();
    expect(poll.state()).toEqual({ data: null, readAt: null, failures: 0, problem: null });
  });
  it("asks anew and never takes the answer it was still waiting for", async () => {
    const { open, slow, asked } = await make();
    const poll = open();
    poll.start();
    const { come } = slow;
    poll.stop();
    happened();
    poll.start();
    expect(asked()).toBe(3);
    await come(answered("from before"));
    expect(poll.state().data).toBeNull();
    await slow.come(answered("from after"));
    expect(poll.state().data).toBe("from after");
  });
  it("keeps what it had where nothing remembers for it", async () => {
    const clock = createHandClock();
    const poll = createPoll(async () => answered("one"), clock);
    running.push(poll);
    poll.start();
    await settled();
    poll.stop();
    poll.start();
    expect(poll.state().data).toBe("one");
  });
});

describe("a poll that asks something else from now on", () => {
  it("draws what was last said to that, as old as that is, and keeps what stands where nothing was", async () => {
    const { clock, memory } = await make();
    const own = createPoll(async () => answered("meta"), clock);
    running.push(own);
    own.start();
    await settled();
    const ageing = createAgeing(own);
    let of = "other";
    const about = () => memory.again(getLines, of === "" ? {} : { query: { of } });
    const poll = createPoll({ ask: async () => (of === "" ? new Promise<Answer<string>>(() => undefined) : answered("other")), last: () => about().last() }, clock);
    running.push(poll);
    poll.start();
    await settled();
    of = "";
    poll.recall();
    expect(poll.state()).toMatchObject({ data: "before", readAt: clock.now() - 24_000, problem: null });
    expect(ageing.state().readAt).toBe(clock.now() - 24_000);
    of = "nothing";
    poll.recall();
    expect(poll.state().data).toBe("before");
  });
  it("still knows that what stands is from the memory alone, and lets it go where the Mac refuses", async () => {
    const { clock, mac, memory } = await make();
    let of = "";
    const about = () => memory.again(getLines, of === "" ? {} : { query: { of } });
    mac.says = () => failed({ kind: "unreached" });
    const poll = createPoll({ ask: () => about().ask(), last: () => about().last() }, clock);
    running.push(poll);
    poll.start();
    await settled();
    of = "nothing";
    poll.recall();
    expect(poll.state().data).toBe("before");
    mac.says = () => failed({ kind: "refused", says: "It is gone.", status: 404 });
    await poll.wake();
    expect(poll.state()).toMatchObject({ data: null, problem: { kind: "refused" } });
  });
});

describe("what is drawn beside a poll and is older", () => {
  it("counts until it is read again", async () => {
    const { clock } = await make();
    const own = createPoll(async () => answered("meta"), clock);
    running.push(own);
    own.start();
    await settled();
    const ageing = createAgeing(own);
    const letGo = vi.fn();
    const older = createOlder(letGo);
    const now = clock.now();
    older(now - 60_000);
    expect(ageing.state().readAt).toBe(now - 60_000);
    older(now - 30_000);
    expect(ageing.state().readAt).toBe(now - 30_000);
    older(null);
    expect(ageing.state().readAt).toBe(now);
    heard(failed({ kind: "unpaired" }));
    expect(letGo).not.toHaveBeenCalled();
    older(now - 60_000);
    heard(failed({ kind: "unreached" }));
    expect(letGo).not.toHaveBeenCalled();
    heard(failed({ kind: "unpaired" }));
    expect(letGo).toHaveBeenCalledTimes(1);
  });
});
