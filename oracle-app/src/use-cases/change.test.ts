import { describe, expect, it, vi } from "vitest";
import { createHandClock, settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import type { Change, Planned } from "../entities/contract/shared";
import type { Assertion, PasskeyFault } from "../entities/passkey";
import { createBusy } from "./busy";
import { type ChangeSteps, createChange } from "./change";

const FREE: Planned = {
  turn: "t1",
  refused: null,
  where: "In Billing",
  was: "6",
  becomes: "4",
  locked: false,
  says: null,
  warning: null,
  steps: [],
  signing: null,
};
const LOCKED: Planned = { ...FREE, turn: "t2", locked: true, signing: { can: true, why_not: null, line: "invariant ..." } };
const ASK = { request: "r1", challenge: "Yw", keys: ["aw"], rp_id: "mac.example" };
const change = (state: Change["state"], more: Partial<Change> = {}): Change => ({
  turn: "t1",
  state,
  ask: state === "asks" ? ASK : null,
  says: `It is ${state}.`,
  holds: null,
  steps: [],
  ...more,
});
const GIVEN: Assertion = { key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" };
const UNREACHED: Answer<never> = failed({ kind: "unreached" });
const refused = (status: number): Answer<never> => failed({ kind: "refused", says: "No.", status });

/** A feature's five steps, each answered as the test says, and a wish that is one word. */
function aChange(over: Partial<ChangeSteps<string>> = {}, before: Planned | null = null) {
  const steps = {
    plan: vi.fn(over.plan ?? (async () => answered(FREE))),
    apply: vi.fn(over.apply ?? (async () => answered(change("working")))),
    look: vi.fn(over.look ?? (async () => answered(change("working")))),
    sign: vi.fn(over.sign ?? (async () => answered(change("done")))),
    decline: vi.fn(over.decline ?? (async () => answered(null))),
  } satisfies ChangeSteps<string>;
  const assert = vi.fn(async (): Promise<Assertion | PasskeyFault> => GIVEN);
  const [clock, busy] = [createHandClock(), createBusy()];
  const made = createChange<string>({ steps, clock, busy, passkey: { can: () => true, assert }, before });
  made.start();
  return { made, steps, assert, clock, busy, state: made.state };
}

/** One that was planned and said yes to. */
async function applied(over: Partial<ChangeSteps<string>> = {}) {
  const at = aChange(over);
  at.made.plan("four");
  await settled();
  await at.made.apply();
  return at;
}
const locked = { plan: async () => answered(LOCKED), apply: async () => answered(change("asks")), look: async () => answered(change("asks")) };

describe("a plan", () => {
  it("is asked for as soon as something is wanted, and writes nothing", async () => {
    const { made, steps, state } = aChange();
    made.plan("four");
    expect(state()).toMatchObject({ planning: true, plan: null });
    await settled();
    expect(steps.plan.mock.calls).toEqual([["four"]]);
    expect(state()).toMatchObject({ planning: false, plan: FREE, run: null });
    expect(steps.apply).not.toHaveBeenCalled();
  });
  it("waits as long as it is told, and is about the last wish", async () => {
    const { made, steps, clock } = aChange();
    made.plan("f", 600);
    made.plan("four", 600);
    await clock.pass(599);
    expect(steps.plan).not.toHaveBeenCalled();
    await clock.pass(1);
    expect(steps.plan.mock.calls).toEqual([["four"]]);
  });
  it("is put away where nothing is wanted any more, and a late answer with it", async () => {
    const { made, state } = aChange();
    made.plan("four");
    made.plan(null);
    await settled();
    expect(state()).toMatchObject({ planning: false, plan: null });
  });
  it("is tried again while nobody answers, but not where it is too long", async () => {
    const plan = vi.fn(async (_: string): Promise<Answer<Planned>> => UNREACHED);
    const { made, state, clock } = aChange({ plan });
    made.plan("four");
    await settled();
    expect(state()).toMatchObject({ planning: true, unplanned: { kind: "unreached" } });
    plan.mockResolvedValue(failed({ kind: "too-long" }));
    await clock.pass(5000);
    expect(state()).toMatchObject({ planning: false, unplanned: { kind: "too-long" } });
    await clock.pass(60_000);
    expect(plan).toHaveBeenCalledTimes(2);
  });
});

describe("the yes", () => {
  it("is sent once, and followed until it is over", async () => {
    const { made, steps, state, clock } = await applied();
    await made.apply();
    expect(steps.apply.mock.calls).toEqual([["t1"]]);
    expect(state()).toMatchObject({ run: FREE, change: { state: "working" } });
    steps.look.mockResolvedValue(answered(change("done")));
    await clock.pass(1000);
    expect(state()).toMatchObject({ change: { state: "done" }, plan: null });
    await clock.pass(10_000);
    expect(steps.look).toHaveBeenCalledTimes(1);
  });
  it("shows what was said yes to before it is sent, so whoever keeps it can", async () => {
    const at = aChange({ apply: () => new Promise(() => undefined) });
    at.made.plan("four");
    await settled();
    void at.made.apply();
    expect(at.state()).toMatchObject({ run: FREE, change: null });
  });
  it("without a plan does nothing", async () => {
    const { made, steps } = aChange({ plan: async () => answered({ ...FREE, turn: null, refused: "No." }) });
    await made.apply();
    made.plan("four");
    await settled();
    await made.apply();
    expect(steps.apply).not.toHaveBeenCalled();
  });
  it("nobody answered is looked for, and never sent again", async () => {
    const { steps, state, clock } = await applied({ apply: async () => UNREACHED });
    expect(state()).toMatchObject({ unsure: false, change: { state: "working" } });
    steps.look.mockResolvedValue(refused(500));
    await clock.pass(1000);
    steps.look.mockResolvedValue(answered(change("done")));
    await clock.pass(5000);
    expect(state().change?.state).toBe("done");
  });
  it.each([
    ["that never arrived", refused(404), { kind: "not-arrived" }],
    ["of a device that is not trusted any more", failed({ kind: "unpaired" }) as Answer<never>, { kind: "unpaired" }],
    ["that came to nothing", answered(change("not_done")), { kind: "not-done", says: "It is not_done." }],
  ])("%s goes back to the wish, says why, and plans it again", async (_name, answer, why) => {
    const { steps, state } = await applied({ apply: async () => UNREACHED, look: async () => answer });
    await settled();
    expect(state()).toMatchObject({ run: null, change: null, unsure: false, why, plan: FREE });
    expect(steps.plan).toHaveBeenCalledTimes(2);
  });
  it("refused says why until something else is wanted", async () => {
    const { made, state } = await applied({ apply: async () => refused(409) });
    expect(state().why).toEqual({ kind: "refused", says: "No.", status: 409 });
    made.plan("three");
    expect(state().why).toBeNull();
  });
  it("hears no new wish while it goes on, and remembers it for after", async () => {
    const { made, steps, state, clock } = await applied();
    made.plan("three");
    await settled();
    expect([steps.plan.mock.calls.length, state().run]).toEqual([1, FREE]);
    steps.look.mockResolvedValue(answered(change("not_done")));
    await clock.pass(1000);
    expect(steps.plan.mock.calls).toEqual([["four"], ["three"]]);
  });
});

describe("found again after a reload", () => {
  it("is looked for at once, and its outcome is not lost when the wish is told", async () => {
    const { made, steps, state } = aChange({ look: async () => answered(change("not_done")) }, LOCKED);
    expect(state().run).toEqual(LOCKED);
    await settled();
    expect(steps.look).toHaveBeenCalledWith("t2");
    expect(state()).toMatchObject({ run: null, why: { kind: "not-done" }, planning: false });
    made.plan("four");
    expect(state()).toMatchObject({ why: { kind: "not-done" }, planning: true });
  });
  it("stops looking when the screen goes, and begins again with it", async () => {
    const { made, steps, clock } = aChange({}, FREE);
    await settled();
    made.stop();
    await clock.pass(60_000);
    expect(steps.look).toHaveBeenCalledTimes(1);
    made.start();
    await settled();
    expect(steps.look).toHaveBeenCalledTimes(2);
  });
});

describe("the passkey", () => {
  it("is asked in the tap itself, with the question already there, and ends it", async () => {
    const { made, assert, state, steps, busy } = await applied(locked);
    expect(state()).toMatchObject({ change: { state: "asks" }, signing: "ready" });
    void made.sign();
    expect(assert).toHaveBeenCalledWith(ASK);
    expect([state().signing, busy.held()]).toEqual(["asking", true]);
    await settled();
    expect(steps.sign).toHaveBeenCalledWith({ request: "r1", ...GIVEN });
    expect([state().change?.state, busy.held()]).toEqual(["done", false]);
  });
  it("is not asked before the Mac has said what for", async () => {
    const { made, assert } = await applied();
    await made.sign();
    expect(assert).not.toHaveBeenCalled();
  });
  it("not given can be given again", async () => {
    const { made, assert, state } = await applied(locked);
    assert.mockResolvedValueOnce("not-given");
    await made.sign();
    expect(state()).toMatchObject({ signing: "not-signed", notSigned: { kind: "not-given" }, change: { state: "asks" } });
    await made.sign();
    expect(state().change?.state).toBe("done");
  });
  it("gone back from tells the Mac once, then plans the wish again", async () => {
    const { made, steps, state } = await applied(locked);
    made.goBack();
    made.goBack();
    expect(state()).toMatchObject({ run: null, change: null, planning: true, plan: null });
    await settled();
    expect(steps.decline.mock.calls).toEqual([["t2"]]);
    expect(state()).toMatchObject({ planning: false, plan: LOCKED });
  });
});

describe("leaving", () => {
  it("declines what waits for the passkey, and puts everything away", async () => {
    const { made, steps, state } = await applied(locked);
    made.leave();
    expect(steps.decline.mock.calls).toEqual([["t2"]]);
    expect(state()).toMatchObject({ run: null, change: null, plan: null, planning: false, why: null });
  });
  it("lets a free change go on, and one that is done be", async () => {
    const free = await applied();
    free.made.leave();
    expect(free.steps.decline).not.toHaveBeenCalled();
    const done = await applied({ ...locked, apply: async () => answered(change("done")) });
    done.made.leave();
    expect(done.steps.decline).not.toHaveBeenCalled();
  });
  it("shows no plan that arrives after it", async () => {
    const { made, state } = aChange();
    made.plan("four");
    made.leave();
    await settled();
    expect(state().plan).toBeNull();
  });
});
