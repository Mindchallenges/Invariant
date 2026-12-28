import { describe, expect, it, vi } from "vitest";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import { createBusy } from "./busy";
import { createPoll } from "./poll";
import type { Page } from "./ports";
import { createRenewal } from "./renew";

describe("polling", () => {
  const make = (answers: (Answer<string> | Error)[]) => {
    const clock = createHandClock();
    const read = vi.fn(async () => {
      const next = answers.length > 1 ? answers.shift() : answers[0];
      if (next === undefined || next instanceof Error) throw next;
      return next;
    });
    return { clock, read, poll: createPoll(read, clock) };
  };

  it("reads every five seconds and tells whoever watches", async () => {
    const { clock, read, poll } = make([answered("a")]);
    const changed = vi.fn();
    const leave = poll.watch(changed);
    poll.start();
    poll.start();
    await settled();
    expect(poll.state().data).toBe("a");
    await clock.pass(10_000);
    expect(read).toHaveBeenCalledTimes(3);
    expect(changed).toHaveBeenCalledTimes(3);
    leave();
    await clock.pass(5000);
    expect(changed).toHaveBeenCalledTimes(3);
  });
  it("is as old as from when it asked: the way back, and a phone that slept meanwhile, count", async () => {
    const clock = createHandClock();
    const asked = clock.now();
    const poll = createPoll(async () => {
      await new Promise<void>((come) => void clock.after(3000, come));
      return answered("a", 2);
    }, clock);
    poll.start();
    await clock.pass(3000);
    expect(poll.state()).toMatchObject({ data: "a", readAt: asked - 2000 });
  });
  it("waits longer after failures and never stops, whatever goes wrong", async () => {
    const { clock, read, poll } = make([new Error("a port that throws"), failed({ kind: "unreached" })]);
    poll.start();
    await settled();
    expect(poll.state()).toMatchObject({ failures: 1, problem: { kind: "unreached" } });
    await clock.pass(9000);
    expect(read).toHaveBeenCalledTimes(1);
    await clock.pass(1000);
    expect(read).toHaveBeenCalledTimes(2);
    await clock.pass(3_600_000);
    expect(read.mock.calls.length).toBeGreaterThan(55);
  });
  it("reads at once when woken, one read at a time", async () => {
    const { clock, read, poll } = make([failed({ kind: "unreached" }), answered("back")]);
    await poll.wake();
    expect(read).not.toHaveBeenCalled();
    poll.start();
    await settled();
    await Promise.all([poll.wake(), poll.wake()]);
    expect(read).toHaveBeenCalledTimes(2);
    expect(poll.state()).toMatchObject({ data: "back", failures: 0 });
    await clock.pass(5000);
    expect(read).toHaveBeenCalledTimes(3);
  });
  it("is quiet after it was stopped, also with a read under way", async () => {
    const { clock, read, poll } = make([answered("a")]);
    poll.start();
    poll.stop();
    await settled();
    await clock.pass(60_000);
    expect(read).toHaveBeenCalledTimes(1);
    poll.start();
    await settled();
    poll.stop();
    await clock.pass(60_000);
    expect(read).toHaveBeenCalledTimes(2);
  });
});

describe("loading the page again", () => {
  const make = (page: Partial<Page> = {}) => {
    let remembered: string | null = null;
    const loadAgain = vi.fn();
    const busy = createBusy();
    const whole: Page = {
      typing: () => false,
      loadedFor: () => remembered,
      rememberLoadedFor: (what) => ((remembered = what), true),
      loadAgain,
      ...page,
    };
    return { busy, loadAgain, renewal: createRenewal("own", whole, busy) };
  };

  it("leaves a page of the same build alone, and one no build is known for", () => {
    const { loadAgain, renewal } = make();
    renewal.saw("own");
    renewal.saw("");
    expect(loadAgain).not.toHaveBeenCalled();
  });
  it("happens once for another build, and once more for the next", () => {
    const { loadAgain, renewal } = make();
    renewal.saw("new");
    renewal.saw("new");
    expect(loadAgain).toHaveBeenCalledTimes(1);
    renewal.saw("newer");
    expect(loadAgain).toHaveBeenCalledTimes(2);
  });
  it("waits while something is being signed", () => {
    const { busy, loadAgain, renewal } = make();
    const release = busy.hold();
    const other = busy.hold();
    release();
    release();
    renewal.saw("new");
    expect(loadAgain).not.toHaveBeenCalled();
    other();
    renewal.saw("new");
    expect(loadAgain).toHaveBeenCalledTimes(1);
  });
  it("waits while a field has the keyboard", () => {
    const { loadAgain, renewal } = make({ typing: () => true });
    renewal.saw("new");
    expect(loadAgain).not.toHaveBeenCalled();
  });
  it("never happens where nothing can be remembered: it would not end", () => {
    const { loadAgain, renewal } = make({ rememberLoadedFor: () => false });
    renewal.saw("new");
    expect(loadAgain).not.toHaveBeenCalled();
  });
  it("follows the page to its HTTPS name", () => {
    const { loadAgain, renewal } = make();
    renewal.moved();
    expect(loadAgain).toHaveBeenCalledTimes(1);
  });
});
