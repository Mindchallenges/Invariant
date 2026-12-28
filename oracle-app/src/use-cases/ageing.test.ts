import { beforeEach, describe, expect, it, vi } from "vitest";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import { createAgeing } from "./ageing";
import { type Poll, createPoll } from "./poll";

const LATER = new Promise<never>(() => undefined);

describe("how old the open page is", () => {
  let clock = createHandClock();
  let own: Poll<string>;
  let running: Poll<unknown>[] = [];
  /** A screen that is read again and again, and what it is answered now. */
  function shows(first: Answer<string>) {
    const screen = { said: first as Answer<string> | Promise<Answer<string>> };
    const poll = createPoll(async () => screen.said, clock);
    running.push(poll);
    poll.start();
    return { screen, poll };
  }
  beforeEach(async () => {
    for (const one of running) one.stop();
    clock = createHandClock();
    own = createPoll(async () => answered("meta"), clock);
    running = [own];
    own.start();
    await settled();
  });
  const age = (of: { state(): { readAt: number | null } }) => clock.now() - (of.state().readAt ?? 0);

  it("is what the Mac says of itself where nothing else is read", () => {
    expect(createAgeing(own).state()).toMatchObject({ data: "meta", readAt: clock.now(), problem: null });
  });
  it("is never told before the Mac said anything of itself", async () => {
    const silent = createPoll(async () => failed({ kind: "unreached" }), clock);
    const ageing = createAgeing(silent);
    shows(answered("lines", 3));
    await settled();
    expect(ageing.state().readAt).toBeNull();
  });
  it("goes by the oldest of what the screen and its sheets show, and tells who watches", async () => {
    const ageing = createAgeing(own);
    const changed = vi.fn();
    const leave = ageing.watch(changed);
    shows(answered("lines", 8));
    const { poll } = shows(answered("a stop", 3));
    await settled();
    expect(age(ageing)).toBe(8000);
    expect(ageing.state().data).toBe("meta");
    expect(changed).toHaveBeenCalled();
    poll.stop();
    expect(age(ageing)).toBe(8000);
    leave();
  });
  it("counts on where the next answer fails, however seldom it is asked again", async () => {
    const ageing = createAgeing(own);
    const { screen } = shows(answered("lines", 2));
    await settled();
    screen.said = failed({ kind: "unreached" });
    const ages: number[] = [];
    for (const seconds of [14, 1, 43]) {
      await clock.pass(seconds * 1000);
      ages.push(age(ageing) / 1000);
    }
    expect(ages).toEqual([16, 17, 60]);
    screen.said = answered("lines", 1);
    await clock.pass(60_000);
    expect(age(ageing)).toBeLessThanOrEqual(6000);
  });
  it("counts on while an answer is long on its way", async () => {
    const ageing = createAgeing(own);
    const { screen } = shows(answered("lines", 2));
    await settled();
    screen.said = LATER;
    await clock.pass(14_000);
    expect(age(ageing)).toBe(16_000);
    await clock.pass(5000);
    expect(age(ageing)).toBe(21_000);
  });
  it("forgets what is not asked any more, since its screen or its sheet was closed", async () => {
    const ageing = createAgeing(own);
    const lines = shows(answered("lines", 8));
    const sheet = shows(answered("a stop", 12));
    await settled();
    expect(age(ageing)).toBe(12_000);
    sheet.poll.stop();
    expect(age(ageing)).toBe(8000);
    lines.poll.stop();
    expect(age(ageing)).toBe(0);
  });
});
