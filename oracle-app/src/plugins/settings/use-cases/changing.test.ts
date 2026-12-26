import { describe, expect, it, vi } from "vitest";
import { aHost, createHandKept } from "../../../../tests/a-host";
import type { Setting } from "../entities/contract";
import { keptOf } from "../entities/kept";
import {
  type AMac,
  CHANGES,
  PLANS,
  SETTINGS,
  UNREACHED,
  aMacWith,
  answered,
  bodies,
  failed,
  open,
  refused,
  settled,
} from "../tests/a-mac";
import { settingOf } from "./changing";

const aMac = (setting: Setting, kept = createHandKept()) => aMacWith({ ...aHost(), kept }, setting);

const { cap, route } = SETTINGS;

/** The cap at 4, planned: a change that is free. */
async function planned(at: AMac = aMac(cap)) {
  at.mac.plan = () => answered(PLANS["cap-4"]);
  const changing = await open(at, cap);
  changing.pick("4");
  await settled();
  return { at, changing };
}

/** "No steps at all", said yes to, and the passkey asked for. */
async function asked(at: AMac = aMac(route), onChanged?: () => void) {
  at.mac.plan = () => answered(PLANS["route-none"]);
  at.mac.apply = () => answered(CHANGES.asks);
  at.mac.change = () => answered(CHANGES.asks);
  const changing = await open(at, route, onChanged);
  changing.pick("none");
  await settled();
  await changing.save();
  return { at, changing };
}

describe("a plan", () => {
  it("is asked for with a pick at once, and nothing is written", async () => {
    const { at, changing } = await planned();
    expect(bodies(at, "plan")).toEqual([{ project: cap.project, key: cap.key, value: "4", everywhere: false }]);
    expect(changing.state().plan?.becomes).toBe("4");
    expect(bodies(at, "apply")).toEqual([]);
  });
  it("waits until the typing rests, and is about the last words", async () => {
    const at = aMac(cap);
    at.mac.plan = () => answered(PLANS["cap-4"]);
    const changing = await open(at, cap);
    changing.write("4");
    await at.clock.pass(300);
    changing.write("42");
    expect(changing.state()).toMatchObject({ planning: true, plan: null });
    await at.clock.pass(599);
    expect(bodies(at, "plan")).toEqual([]);
    await at.clock.pass(1);
    expect(bodies(at, "plan")).toMatchObject([{ value: "42" }]);
  });
  it("is dropped when it is about an older draft", async () => {
    const at = aMac(cap);
    let late = (_: ReturnType<typeof answered<(typeof PLANS)["cap-4"]>>) => {};
    at.mac.plan = ({ value }) =>
      value === "4" ? new Promise((done) => (late = done)) : answered(PLANS["cap-none"]);
    const changing = await open(at, cap);
    changing.pick("4");
    changing.pick(null);
    await settled();
    late(answered(PLANS["cap-4"]));
    await settled();
    expect(changing.state().plan?.becomes).toBe("No limit");
  });
  it("is not asked for where nothing changed, or nothing whole is there", async () => {
    const { at, changing } = await planned();
    changing.pick("6");
    expect(changing.state()).toMatchObject({ draft: null, plan: null, planning: false });
    changing.write("");
    await at.clock.pass(1000);
    expect(changing.state()).toMatchObject({ draft: { value: "" }, planning: false });
    expect(bodies(at, "plan")).toHaveLength(1);
  });
  it("is tried again while the Mac does not answer, and says so", async () => {
    const at = aMac(cap);
    const changing = await open(at, cap);
    changing.pick("4");
    await settled();
    expect(changing.state()).toMatchObject({ planning: true, unplanned: { kind: "unreached" } });
    at.mac.plan = () => answered(PLANS["cap-4"]);
    await at.clock.pass(5000);
    expect(changing.state()).toMatchObject({ planning: false, unplanned: null, plan: { becomes: "4" } });
  });
  it("is not tried again where the text is too long", async () => {
    const at = aMac(cap);
    at.mac.plan = () => failed({ kind: "too-long" });
    const changing = await open(at, cap);
    changing.pick("4");
    await settled();
    expect(changing.state()).toMatchObject({ planning: false, unplanned: { kind: "too-long" } });
  });
  it("is made for every project where that is ticked, with the value that stands", async () => {
    const at = aMac(cap);
    at.mac.plan = () => answered(PLANS["cap-4-busy"]);
    const changing = await open(at, cap);
    changing.everywhere(true);
    changing.pick("4");
    changing.everywhere(false);
    await settled();
    expect(bodies(at, "plan")).toMatchObject([
      { value: "6", everywhere: true },
      { value: "4", everywhere: true },
      { value: "4", everywhere: false },
    ]);
  });
});

describe("what is picked", () => {
  it("survives a refresh of the page's data", async () => {
    const { at, changing } = await planned();
    at.mac.setting = answered({ ...cap, value: "9", typed: "9" });
    await at.clock.pass(5000);
    expect(changing.state()).toMatchObject({ data: { value: "9" }, draft: { value: "4" }, plan: { becomes: "4" } });
  });
  it("survives a reload of the page, and is asked about again", async () => {
    const first = await planned();
    first.changing.stop();
    const at = aMac(cap, first.at.kept);
    at.mac.plan = () => answered(PLANS["cap-4"]);
    const changing = await open(at, cap);
    expect(changing.state()).toMatchObject({ draft: { value: "4" }, plan: { becomes: "4" } });
  });
  it("survives a refusal, whose words are shown", async () => {
    const { at, changing } = await planned();
    at.mac.apply = () => refused("It has changed since you looked at it.");
    await changing.save();
    await settled();
    expect(changing.state()).toMatchObject({
      run: null,
      draft: { value: "4" },
      plan: { becomes: "4" },
      why: { kind: "refused", says: "It has changed since you looked at it." },
    });
    changing.pick("3");
    expect(changing.state().why).toBeNull();
  });
  it("goes when it is left", async () => {
    const { at, changing } = await planned();
    changing.leave();
    expect(changing.state()).toMatchObject({ draft: null, plan: null });
    expect(at.kept.read()).toBeNull();
    expect(bodies(at, "decline")).toEqual([]);
  });
});

describe("saving", () => {
  it("is sent once, however often it is tapped, and followed to its end", async () => {
    const onChanged = vi.fn();
    const at = aMac(cap);
    at.mac.plan = () => answered(PLANS["cap-4"]);
    at.mac.apply = () => answered(CHANGES.working);
    at.mac.change = () => answered(CHANGES.working);
    const changing = await open(at, cap, onChanged);
    changing.pick("4");
    await settled();
    await Promise.all([changing.save(), changing.save()]);
    changing.pick("5");
    await changing.save();
    expect(bodies(at, "apply")).toEqual([{ turn: PLANS["cap-4"].turn }]);
    expect(changing.state()).toMatchObject({ run: { becomes: "4" }, draft: { value: "4" }, change: { state: "working" } });
    at.mac.change = () => answered(CHANGES.saved);
    at.mac.setting = answered({ ...cap, value: "4", typed: "4" });
    await at.clock.pass(1000);
    expect(changing.state()).toMatchObject({ change: { state: "done" }, draft: null, data: { value: "4" } });
    expect(onChanged).toHaveBeenCalledTimes(1);
    expect(at.kept.read()).toBeNull();
    const looks = at.looks.filter((look) => look.startsWith("/settings/change")).length;
    await at.clock.pass(3000);
    expect(at.looks.filter((look) => look.startsWith("/settings/change"))).toHaveLength(looks);
  });
  it("without a plan does nothing", async () => {
    const at = aMac(cap);
    const changing = await open(at, cap);
    await changing.save();
    at.mac.plan = () => answered(PLANS["cap-word"]);
    changing.pick("many");
    await settled();
    await changing.save();
    expect(bodies(at, "apply")).toEqual([]);
  });
  it("is looked for where nobody answered, and never sent again", async () => {
    const { at, changing } = await planned();
    await changing.save();
    expect(changing.state()).toMatchObject({ unsure: true, run: { becomes: "4" } });
    at.mac.change = () => refused("Its settings cannot be read now.", 500);
    await at.clock.pass(5000);
    expect(changing.state().unsure).toBe(true);
    at.mac.change = () => answered(CHANGES.saved);
    await at.clock.pass(5000);
    expect(changing.state()).toMatchObject({ unsure: false, change: { state: "done" } });
    expect(bodies(at, "apply")).toHaveLength(1);
  });
  it("says so where the yes never arrived, and keeps what was picked", async () => {
    const { at, changing } = await planned();
    at.mac.change = () => refused("There is no such change.", 404);
    await changing.save();
    await settled();
    expect(changing.state()).toMatchObject({ run: null, why: { kind: "not-arrived" }, draft: { value: "4" }, plan: { becomes: "4" } });
  });
  it("ends where this device is not trusted any more", async () => {
    const { at, changing } = await planned();
    at.mac.change = () => failed({ kind: "unpaired" });
    await changing.save();
    expect(changing.state()).toMatchObject({ run: null, why: { kind: "unpaired" } });
  });
  it("is found again after a reload of the page", async () => {
    const first = await planned();
    first.at.mac.apply = () => answered(CHANGES.working);
    await first.changing.save();
    first.changing.stop();
    const at = aMac(cap, first.at.kept);
    at.mac.change = () => answered(CHANGES.saved);
    const changing = await open(at, cap);
    expect(changing.state()).toMatchObject({ run: { becomes: "4" }, change: { says: "Changed to 4." } });
    expect(bodies(at, "apply")).toEqual([]);
  });
  it("that was not done says why and goes back to the choice", async () => {
    const { at, changing } = await planned();
    at.mac.apply = () => answered({ ...CHANGES.declined, says: "It could not be kept." });
    await changing.save();
    await settled();
    expect(changing.state()).toMatchObject({ run: null, why: { kind: "not-done", says: "It could not be kept." }, plan: { becomes: "4" } });
  });
});

describe("the passkey", () => {
  it("is asked with what the Mac gave, and its answer ends the change", async () => {
    const onChanged = vi.fn();
    const { at, changing } = await asked(undefined, onChanged);
    at.mac.sign = () => answered(CHANGES.signed);
    expect(changing.state()).toMatchObject({ change: { state: "asks" }, signing: "ready" });
    await changing.sign();
    expect(bodies(at, "sign")).toEqual([
      { request: CHANGES.asks.ask?.request, key_id: "k", authenticator_data: "a", client_data_json: "c", signature: "s" },
    ]);
    expect(changing.state()).toMatchObject({ change: { state: "done" } });
    expect(onChanged).toHaveBeenCalledTimes(1);
  });
  it("is not asked before the Mac has said what for", async () => {
    const at = aMac(route);
    at.mac.plan = () => answered(PLANS["route-none"]);
    at.mac.apply = () => answered(CHANGES.preparing);
    const changing = await open(at, route);
    changing.pick("none");
    await settled();
    await changing.sign();
    await changing.save();
    await changing.sign();
    expect(bodies(at, "sign")).toEqual([]);
  });
  it("that was not given can be given again", async () => {
    const { at, changing } = await asked();
    at.passkey.assert = async () => "not-given";
    await changing.sign();
    expect(changing.state()).toMatchObject({ signing: "not-signed", notSigned: { kind: "not-given" }, change: { state: "asks" } });
    at.passkey.assert = async () => ({ key_id: "k", authenticator_data: "a", client_data_json: "c", signature: "s" });
    at.mac.sign = () => answered(CHANGES.signed);
    await changing.sign();
    expect(changing.state().change?.state).toBe("done");
  });
  it("whose signature nobody answered is followed all the same", async () => {
    const { at, changing } = await asked();
    await changing.sign();
    expect(changing.state()).toMatchObject({ notSigned: { kind: "unreached" } });
    at.mac.change = () => answered(CHANGES.signed);
    await at.clock.pass(1000);
    expect(changing.state().change?.state).toBe("done");
  });
  it("can be gone back from: the Mac is told, and the pick stays", async () => {
    const { at, changing } = await asked();
    changing.goBack();
    expect(changing.state()).toMatchObject({ run: null, change: null, draft: { value: "none" }, planning: true });
    await settled();
    expect(at.sent.map((one) => one.to)).toEqual(["plan", "apply", "decline", "plan"]);
    expect(changing.state()).toMatchObject({ planning: false, plan: { becomes: "No steps at all" } });
    changing.goBack();
    expect(bodies(at, "decline")).toHaveLength(1);
  });
  it("is declined when the setting is left while it is asked for", async () => {
    const { at, changing } = await asked();
    changing.leave();
    expect(bodies(at, "decline")).toEqual([{ turn: PLANS["route-none"].turn }]);
    expect(at.kept.read()).toBeNull();
  });
  it("is found again after a reload, with what it is for", async () => {
    const first = await asked();
    expect(keptOf(first.at.kept.read(), settingOf(route.project, route.key))?.run?.warning).toBe("Nothing checks the work before it lands.");
    first.changing.stop();
    const at = aMac(route, first.at.kept);
    at.mac.change = () => answered(CHANGES.asks);
    const changing = await open(at, route);
    expect(changing.state()).toMatchObject({ run: { was: "A new feature" }, change: { state: "asks" } });
  });
});

it("says so while the setting cannot be read, and tries again", async () => {
  const at = aMac(cap, createHandKept("not of this page"));
  at.mac.setting = UNREACHED;
  const changing = await open(at, cap);
  expect(changing.state()).toMatchObject({ data: null, problem: { kind: "unreached" } });
  changing.pick("4");
  changing.everywhere(true);
  changing.goBack();
  expect(changing.state().draft).toBeNull();
  at.mac.setting = answered(cap);
  await at.clock.pass(10_000);
  expect(changing.state()).toMatchObject({ data: { title: "Tasks started a day" }, problem: null });
});
