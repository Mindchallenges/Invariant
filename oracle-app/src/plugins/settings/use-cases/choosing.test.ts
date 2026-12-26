import { describe, expect, it } from "vitest";
import { aHost, createHandKept } from "../../../../tests/a-host";
import { type AMac, CHANGES, PLANS, TASKS, aMacWith, answered, bodies, refused, settled } from "../tests/a-mac";
import { createChoosing } from "./choosing";

const TASK = TASKS.free;

function aMac(kept = createHandKept()): AMac {
  const at = aMacWith({ ...aHost(), kept });
  at.mac.task = answered(TASK);
  at.mac.workPlan = ({ model }) => answered(model === "fable" ? PLANS["task-bigger"] : PLANS["task-smaller"]);
  return at;
}

/** The task open on it, already read. */
async function open(at: AMac, stop = TASK.stop) {
  const choosing = createChoosing({ ...at, stop });
  choosing.start();
  await settled();
  return choosing;
}

describe("a waiting task's model and effort", () => {
  it("is read by its stop, and nothing is picked", async () => {
    const at = aMac();
    const choosing = await open(at);
    expect(at.looks).toEqual([`/settings/task?${new URLSearchParams({ stop: TASK.stop }).toString()}`]);
    expect(choosing.state()).toMatchObject({ data: { title: TASK.title }, draft: null, plan: null, planning: false });
  });
  it("is one plan for both lists, each pick beside what holds for the other", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "sonnet" });
    choosing.pick({ effort: "low" });
    choosing.pick({ model: null });
    await settled();
    expect(bodies(at, "task/plan")).toEqual([
      { stop: TASK.stop, model: "sonnet", effort: null },
      { stop: TASK.stop, model: "sonnet", effort: "low" },
      { stop: TASK.stop, model: null, effort: "low" },
    ]);
  });
  it("begins with what the task has of its own", async () => {
    const at = aMac();
    at.mac.task = answered(TASKS.own);
    const choosing = await open(at, TASKS.own.stop);
    choosing.pick({ model: "sonnet" });
    expect(bodies(at, "task/plan")).toEqual([{ stop: TASKS.own.stop, model: "sonnet", effort: "low" }]);
  });
  it("is asked nothing about once both are again what the task has", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "sonnet" });
    await settled();
    choosing.pick({ model: null });
    expect(choosing.state()).toMatchObject({ draft: null, plan: null, planning: false });
    expect(at.kept.read()).toBeNull();
  });
  it("is saved once, and followed to its end", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "sonnet" });
    await settled();
    at.mac.apply = () => answered(CHANGES.working);
    at.mac.change = () => answered(CHANGES["task-saved"]);
    await Promise.all([choosing.save(), choosing.save()]);
    await at.clock.pass(1000);
    expect(bodies(at, "apply")).toEqual([{ turn: PLANS["task-smaller"].turn }]);
    expect(choosing.state()).toMatchObject({ change: { says: "Changed to Sonnet, high effort." }, draft: null });
  });
  it("is signed with one passkey for both", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "fable" });
    choosing.pick({ effort: "max" });
    await settled();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    at.mac.sign = () => answered(CHANGES["task-signed"]);
    await choosing.save();
    await choosing.sign();
    expect(bodies(at, "sign")).toHaveLength(1);
    expect(choosing.state().change?.says).toBe("Changed to Fable, high effort.");
  });
  it("outlives a reload of the page, of the same task alone", async () => {
    const first = aMac();
    const before = await open(first);
    before.pick({ model: "fable" });
    before.stop();
    const again = await open(aMac(first.kept));
    expect(again.state()).toMatchObject({ draft: { model: "fable", effort: null }, plan: { becomes: "Fable, high effort" } });
    again.stop();
    expect((await open(aMac(first.kept), TASKS.own.stop)).state().draft).toBeNull();
  });
  it("puts away what was picked once the task is under way", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "fable" });
    await settled();
    at.mac.task = answered(TASKS["under-way"]);
    await at.clock.pass(5000);
    expect(choosing.state()).toMatchObject({ data: { fixed: TASKS["under-way"].fixed }, draft: null, plan: null });
    expect(at.kept.read()).toBeNull();
    choosing.pick({ model: "sonnet" });
    expect(choosing.state().draft).toBeNull();
  });
  it("tells the Mac when it is left while the passkey is asked for", async () => {
    const at = aMac();
    const choosing = await open(at);
    choosing.pick({ model: "fable" });
    await settled();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    await choosing.save();
    choosing.leave();
    expect(bodies(at, "decline")).toEqual([{ turn: PLANS["task-bigger"].turn }]);
    expect(at.kept.read()).toBeNull();
  });
  it("says why it is not there", async () => {
    const at = aMac();
    at.mac.task = refused("This task is not on the line any more.", 404);
    expect((await open(at)).state()).toMatchObject({ data: null, problem: { says: "This task is not on the line any more." } });
  });
});
