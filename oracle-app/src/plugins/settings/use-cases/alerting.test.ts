import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../../../tests/a-host";
import { GIVEN, aBrowser } from "../tests/a-browser";
import { ALERTS, type AMac, UNREACHED, aMacWith, answered, bodies, refused, settled } from "../tests/a-mac";
import { getAlerts } from "../entities/contract";
import { createAlerting, standingHere } from "./alerting";

const { off: OFF, on: ON, lost: LOST, plain: PLAIN } = ALERTS;

async function open(alerts = OFF, browser = aBrowser()) {
  const at: AMac = aMacWith(aHost());
  at.mac.alerts = answered(alerts);
  const onChanged = vi.fn();
  const alerting = createAlerting({ ...at, browser, onChanged });
  alerting.start();
  await settled();
  return { at, browser, alerting, onChanged };
}
const here = { why: null, endpoint: GIVEN.endpoint };

describe("how the alerts of this device stand", () => {
  it("is known once the Mac and the browser have both said it", async () => {
    const { alerting } = await open();
    expect(standingHere(alerting.state())).toEqual({ step: "off" });
    expect(standingHere({ alerts: ON, here: null })).toEqual({ step: "unread" });
    expect(standingHere({ alerts: null, here })).toEqual({ step: "unread" });
  });
  it("is never remembered for the next time: the browser is given a key out of it", async () => {
    const { at, alerting } = await open();
    expect(alerting.state().alerts).toEqual(OFF);
    expect(at.reader.again(getAlerts).last()).toBeNull();
  });
  it("is on where both have it, and let go of where only the Mac has", () => {
    expect(standingHere({ alerts: ON, here })).toEqual({ step: "on" });
    expect(standingHere({ alerts: ON, here: { why: null, endpoint: null } })).toEqual({ step: "let-go" });
    expect(standingHere({ alerts: OFF, here })).toEqual({ step: "off" });
  });
  it("is that they cannot be had, for the Mac's reason before the browser's", () => {
    const blocked = { why: "refused", endpoint: null } as const;
    expect(standingHere({ alerts: PLAIN, here: blocked })).toEqual({ step: "cannot", says: PLAIN.why_not });
    expect(standingHere({ alerts: OFF, here: blocked })).toEqual({ step: "cannot", why: "refused" });
    expect(standingHere({ alerts: ON, here: blocked })).toEqual({ step: "cannot", why: "refused" });
  });
  it("is looked at again when somebody is back from the device's settings", async () => {
    const { alerting, browser } = await open(OFF, aBrowser({ why: "refused", endpoint: null }));
    browser.here = { why: null, endpoint: null };
    await alerting.wake();
    await settled();
    expect(standingHere(alerting.state())).toEqual({ step: "off" });
  });
});

describe("turning them on", () => {
  it("asks the browser in the tap itself, then tells the Mac", async () => {
    const { at, alerting, browser, onChanged } = await open();
    at.mac.alertsOn = () => ((at.mac.alerts = answered(ON)), answered(ON));
    const turning = alerting.turnOn();
    // Before anything was waited for: a browser asks nowhere else.
    expect(browser.asked).toEqual([`on ${OFF.key}`]);
    expect(at.busy.held()).toBe(true);
    await turning;
    expect(bodies(at, "/alerts")).toEqual([GIVEN]);
    expect(alerting.state()).toMatchObject({ alerts: { on: true }, here, doing: null, fault: null });
    expect([onChanged.mock.calls.length, at.busy.held()]).toEqual([1, false]);
  });
  it("happens once, however often it is tapped", async () => {
    const { at, alerting, browser } = await open();
    at.mac.alertsOn = () => answered(ON);
    await Promise.all([alerting.turnOn(), alerting.turnOn(), alerting.test()]);
    expect([browser.asked.length, at.sent.length]).toEqual([1, 1]);
  });
  it("without a key does nothing", async () => {
    const { alerting, browser } = await open(PLAIN);
    await alerting.turnOn();
    expect(browser.asked).toEqual([]);
  });
  it("sends nothing where they were refused, or the browser could not", async () => {
    const { at, alerting, browser } = await open();
    browser.gives = "refused";
    browser.here = { why: "refused", endpoint: null };
    await alerting.turnOn();
    expect(standingHere(alerting.state())).toEqual({ step: "cannot", why: "refused" });
    browser.gives = "failed";
    await alerting.turnOn();
    expect(alerting.state().fault).toEqual({ kind: "failed" });
    expect(at.sent).toEqual([]);
  });
  it("says why the Mac did not take it, and can be done again", async () => {
    const { at, alerting } = await open();
    at.mac.alertsOn = () => refused("This browser’s service for alerts is not one Oracle sends to.");
    await alerting.turnOn();
    expect(alerting.state().fault).toMatchObject({ kind: "refused" });
    at.mac.alertsOn = () => UNREACHED;
    await alerting.turnOn();
    expect(alerting.state()).toMatchObject({ fault: { kind: "unreached" }, alerts: { on: false } });
  });
});

describe("while they are on", () => {
  it("they are turned off at the Mac first, then in the browser", async () => {
    const { at, alerting, browser, onChanged } = await open(ON, aBrowser(here));
    at.mac.alertsOff = () => ((at.mac.alerts = answered(OFF)), answered(OFF));
    await alerting.turnOff();
    expect(bodies(at, "/alerts/off")).toEqual([{ endpoint: GIVEN.endpoint }]);
    expect(browser.asked).toEqual(["off"]);
    expect(standingHere(alerting.state())).toEqual({ step: "off" });
    expect(onChanged).toHaveBeenCalledTimes(1);
  });
  it("they stay on where the Mac did not answer", async () => {
    const { alerting, browser } = await open(ON, aBrowser(here));
    await alerting.turnOff();
    expect(browser.asked).toEqual([]);
    expect(alerting.state().fault).toEqual({ kind: "unreached" });
    expect(standingHere(alerting.state())).toEqual({ step: "on" });
  });
  it("a test goes to this device, or says why not", async () => {
    const { at, alerting, onChanged } = await open(ON, aBrowser(here));
    at.mac.alertsTest = () => answered(ON);
    await alerting.test();
    expect(alerting.state()).toMatchObject({ sent: true, fault: null });
    at.mac.alertsTest = () => refused("It did not go: the service did not answer.");
    await alerting.test();
    expect(alerting.state()).toMatchObject({ sent: false, fault: { says: "It did not go: the service did not answer." } });
    expect(bodies(at, "/alerts/test")).toEqual([null, null]);
    expect(onChanged).not.toHaveBeenCalled();
  });
  it("a test by which the device was dropped is looked into at once, and whoever shows it is told", async () => {
    const { at, alerting, onChanged } = await open(ON, aBrowser(here));
    at.mac.alertsTest = () => ((at.mac.alerts = answered(LOST)), refused("It did not go."));
    await alerting.test();
    expect(standingHere(alerting.state())).toEqual({ step: "off" });
    expect(alerting.state()).toMatchObject({ alerts: { says: LOST.says }, fault: { says: "It did not go." }, sent: false });
    expect(onChanged).toHaveBeenCalledTimes(1);
  });
  it("they are looked at after a failed test, though a look from before it was still under way", async () => {
    const { at, alerting } = await open(ON, aBrowser(here));
    let late = (_: typeof at.mac.alerts) => {};
    at.mac.alerts = new Promise((done) => (late = done as typeof late));
    const woken = alerting.wake();
    at.mac.alertsTest = () => ((at.mac.alerts = answered(LOST)), refused("It did not go."));
    const tested = alerting.test();
    late(answered(ON));
    await Promise.all([woken, tested]);
    expect(alerting.state().alerts?.on).toBe(false);
  });
  it("whoever shows them is told where they went by themselves", async () => {
    const { at, alerting, onChanged } = await open(ON, aBrowser(here));
    at.mac.alerts = answered(LOST);
    await alerting.wake();
    await alerting.wake();
    expect(onChanged).toHaveBeenCalledTimes(1);
  });
  it("what came of a tap stays where the next look brings nothing", async () => {
    const { at, alerting } = await open(ON, aBrowser(here));
    at.mac.alertsOff = () => answered(OFF);
    await alerting.turnOff();
    at.mac.alerts = UNREACHED;
    await alerting.wake();
    expect(alerting.state()).toMatchObject({ alerts: { on: false }, problem: { kind: "unreached" } });
  });
  it("a look that was under way before a tap does not undo what came of it", async () => {
    const { at, alerting } = await open(ON, aBrowser(here));
    let late = (_: typeof at.mac.alerts) => {};
    at.mac.alerts = new Promise((done) => (late = done as typeof late));
    const woken = alerting.wake();
    at.mac.alertsOff = () => answered(OFF);
    await alerting.turnOff();
    at.mac.alerts = answered(OFF);
    late(answered(ON));
    await woken;
    expect(alerting.state().alerts?.on).toBe(false);
  });
});
