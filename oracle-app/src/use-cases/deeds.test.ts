import { describe, expect, it, onTestFinished, vi } from "vitest";
import { aHost } from "../../tests/a-host";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import { createBusy } from "./busy";
import { createChange } from "./change";
import { deeds } from "./deeds";

/** How often it was said that something was done. */
function counted() {
  const told = vi.fn();
  onTestFinished(deeds.watch(told));
  return { times: () => told.mock.calls.splice(0).length };
}

describe("an action", () => {
  const JOB = { id: "j1", state: "running", ok: null, headline: "", line: "", why: null, output: "", over: null };
  const make = () => {
    const recorded: Record<string, Answer<unknown>> = {
      "GET /api/v1/confirm?key=k": answered({ key: "k", run: "Do it", nonce: "n" }),
      "POST /api/v1/act": answered(JOB),
      "GET /api/v1/job?id=j1": answered(JOB),
    };
    return { recorded, ...aHost(recorded) };
  };

  it("is told once more when it is over, which is later than its yes", async () => {
    const { actions, clock, recorded } = make();
    const told = counted();
    await actions.ask("k");
    expect(told.times()).toBe(0);
    await actions.run();
    // The yes went out and came back.
    expect(told.times()).toBe(2);
    await clock.pass(1000);
    expect(told.times()).toBe(0);
    recorded["GET /api/v1/job?id=j1"] = answered({ ...JOB, state: "done", ok: true });
    await clock.pass(1000);
    expect(told.times()).toBe(1);
  });
  it("is told where nobody knows any more what became of it", async () => {
    const { actions, clock, recorded } = make();
    await actions.ask("k");
    await actions.run();
    const told = counted();
    recorded["GET /api/v1/job?id=j1"] = failed({ kind: "refused", says: "Nobody knows it.", status: 404 });
    await clock.pass(1000);
    expect([actions.state().step, told.times()]).toEqual(["stopped", 1]);
  });
});

describe("a change", () => {
  const planned = { turn: "t1", locked: false };
  const change = (state: string) => answered({ turn: "t1", state, ask: null, says: "", holds: null, steps: [] }) as Answer<never>;

  it.each(["done", "not_done"])("is told when it is %s, which is later than its yes", async (end) => {
    const clock = createHandClock();
    let says = "working";
    const steps = {
      plan: async () => answered(planned),
      apply: async () => change("working"),
      look: async () => change(says),
      sign: async () => change("working"),
      decline: async () => answered(null),
    };
    const made = createChange<string, typeof planned>({ steps, clock, busy: createBusy(), passkey: { can: () => false, assert: vi.fn() }, before: null });
    made.start();
    made.plan("this");
    await settled();
    await made.apply();
    const told = counted();
    await clock.pass(1000);
    expect(told.times()).toBe(0);
    says = end;
    await clock.pass(1000);
    expect(told.times()).toBe(1);
    made.stop();
  });
});
