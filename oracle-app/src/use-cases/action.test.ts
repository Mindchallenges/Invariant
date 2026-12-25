import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../tests/a-host";
import { settled } from "../../tests/hand-clock";
import { type Answer, answered, failed } from "../entities/answer";
import type { Confirm, Job } from "../entities/contract/actions";

const confirm: Confirm = {
  key: "billing|pause",
  title: "Pause Billing?",
  sentence: "Nothing new starts there.",
  place: "In Billing",
  ends: [],
  run: "Pause it",
  refused: null,
  nonce: "n1",
  expires: 1,
  technical: [],
};
const job: Job = { id: "j1", state: "running", ok: null, headline: "Pausing", line: "It runs.", why: null, output: "", over: null };
const done: Job = { ...job, state: "done", ok: true, headline: "Paused" };

const CONFIRM = "GET /api/v1/confirm?key=billing%7Cpause";
const ACT = "POST /api/v1/act";
const JOB = "GET /api/v1/job?id=j1";

const make = (answers: Record<string, Answer<unknown>> = {}, keptId: string | null = null) => {
  const recorded: Record<string, Answer<unknown>> = {
    [CONFIRM]: answered(confirm),
    [ACT]: answered(job),
    [JOB]: answered(job),
    ...answers,
  };
  return { recorded, ...aHost(recorded, keptId) };
};
const gone = failed({ kind: "refused", says: "Nobody knows it.", status: 404 });

describe("an action", () => {
  it("is asked about, confirmed with its nonce, and followed until it is done", async () => {
    const { actions, busy, clock, kept, recorded, sent } = make();
    const steps: string[] = [];
    actions.watch(() => steps.push(actions.state().step));
    await actions.ask("billing|pause");
    expect(actions.state()).toEqual({ step: "asked", confirm });
    expect([sent, busy.held()]).toEqual([[], true]);
    await actions.run();
    expect(sent).toEqual([{ address: "/api/v1/act", body: { key: "billing|pause", nonce: "n1" } }]);
    expect([actions.state(), kept.read(), busy.held()]).toEqual([{ step: "running", job }, "j1", false]);
    await clock.pass(1000);
    recorded[JOB] = answered(done);
    await clock.pass(1000);
    expect([actions.state(), kept.read()]).toEqual([{ step: "done", job: done, again: true }, null]);
    expect(steps).toEqual(["asking", "asked", "sending", "running", "running", "done"]);
  });
  it("carries a note into the question, and into the one asked again", async () => {
    const NOTED = "GET /api/v1/confirm?key=billing%7Cdone&note=by+hand";
    const { actions, recorded } = make({ [NOTED]: failed({ kind: "unreached" }) });
    await actions.ask("billing|done", "by hand");
    expect(actions.state()).toEqual({ step: "stopped", why: { kind: "unreached" } });
    recorded[NOTED] = answered(confirm);
    await actions.askAgain();
    expect(actions.state().step).toBe("asked");
  });
  it("does not run before it was asked, nor where it may not", async () => {
    const refused = { ...confirm, run: null, nonce: null, refused: "It is not there any more." };
    const { actions, sent } = make({ [CONFIRM]: answered(refused) });
    await actions.run();
    await actions.ask("billing|pause");
    await actions.run();
    expect([sent, actions.state().step]).toEqual([[], "asked"]);
  });
  it("runs once, however often the button is tapped", async () => {
    const { actions, sent } = make();
    await actions.ask("billing|pause");
    await Promise.all([actions.run(), actions.run()]);
    expect(sent).toHaveLength(1);
  });
  it("tells a yes nobody answered from one that was refused", async () => {
    const late = make({ [ACT]: failed({ kind: "unreached" }) });
    await late.actions.ask("billing|pause");
    await late.actions.run();
    expect(late.actions.state()).toEqual({ step: "stopped", why: { kind: "unsure" } });
    const moved = failed({ kind: "refused", says: "It moved.", status: 409 });
    const no = make({ [ACT]: moved });
    await no.actions.ask("billing|pause");
    await no.actions.run();
    expect(no.actions.state()).toEqual({ step: "stopped", why: { kind: "refused", says: "It moved.", status: 409 } });
  });
  it("keeps looking while the Mac is away, and stops where it knows nothing any more", async () => {
    const { actions, clock, kept, recorded } = make({ [JOB]: failed({ kind: "unreached" }) });
    await actions.ask("billing|pause");
    await actions.run();
    await clock.pass(120_000);
    expect(actions.state()).toEqual({ step: "running", job });
    recorded[JOB] = gone;
    await clock.pass(60_000);
    expect([actions.state(), kept.read()]).toEqual([{ step: "stopped", why: { kind: "gone" } }, null]);
  });
  it("says so where the device is not paired any more", async () => {
    const { actions, clock } = make({ [JOB]: failed({ kind: "unpaired" }) });
    await actions.ask("billing|pause");
    await actions.run();
    await clock.pass(1000);
    expect(actions.state()).toEqual({ step: "stopped", why: { kind: "unpaired" } });
  });
  it("shows no answer to what was put away or asked over", async () => {
    const { actions, busy, clock, kept, recorded } = make();
    const first = actions.ask("billing|pause");
    actions.dismiss();
    await first;
    expect(actions.state()).toEqual({ step: "none" });
    await actions.ask("billing|pause");
    const yes = actions.run();
    actions.dismiss();
    await yes;
    expect([actions.state().step, busy.held(), kept.read()]).toEqual(["none", false, null]);
    await actions.ask("billing|pause");
    await actions.run();
    recorded[JOB] = gone;
    const look = clock.pass(1000);
    actions.dismiss();
    await look;
    expect(actions.state().step).toBe("none");
  });
  it("is found again after a reload", async () => {
    const { actions, recorded } = make({ [JOB]: answered(done) }, "j1");
    actions.resume();
    expect(actions.state()).toEqual({ step: "running", job: null });
    await settled();
    expect(actions.state()).toEqual({ step: "done", job: done, again: false });
    actions.resume();
    recorded[JOB] = gone;
    await actions.askAgain();
    expect(actions.state()).toEqual({ step: "none" });
    make().actions.resume();
  });
  it("shows how an earlier one ended, which cannot be asked for again", async () => {
    const { actions, recorded } = make({ [JOB]: answered(done) });
    await actions.ask("billing|pause");
    actions.look("j1");
    expect(actions.state()).toEqual({ step: "running", job: null });
    await settled();
    expect(actions.state()).toEqual({ step: "done", job: done, again: false });
    recorded[JOB] = gone;
    actions.look("j1");
    await settled();
    expect(actions.state()).toEqual({ step: "stopped", why: { kind: "gone" } });
  });
  it("tells nobody who stopped watching", async () => {
    const { actions } = make();
    const changed = vi.fn();
    actions.watch(changed)();
    await actions.ask("billing|pause");
    expect(changed).not.toHaveBeenCalled();
  });
});
