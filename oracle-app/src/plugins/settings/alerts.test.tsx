import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import settings from ".";
import type { Alerts } from "./entities/contract";
import { ALERTS, LISTS, UNREACHED, aMacWith, answered, bodies, refused, settled } from "./tests/a-mac";

const { off: OFF, on: ON, failing, lost, plain, unable, "plain-on": plainOn } = ALERTS;
const ENDPOINT = "https://push.example/one";
const PROJECT = LISTS.billing.project ?? "";

/** The list, with how the alerts stand in their row. */
const listed = (value: string) =>
  answered({
    ...LISTS.billing,
    groups: LISTS.billing.groups.map((group) => ({
      ...group,
      rows: group.rows.map((row) => (row.key === "door.alerts" ? { ...row, value } : row)),
    })),
  });

/** What the browser has: a subscription, or none. */
let endpoint: string | null = null;
let refusal: Error | null = null;
const pushManager = {
  getSubscription: async () => (endpoint === null ? null : { endpoint, unsubscribe: async () => ((endpoint = null), true) }),
  subscribe: vi.fn(async () => {
    if (refusal !== null) throw refusal;
    endpoint = ENDPOINT;
    return { toJSON: () => ({ endpoint: ENDPOINT, keys: { p256dh: "cA", auth: "YQ" } }) };
  }),
};

beforeEach(() => {
  [endpoint, refusal] = [null, null];
  pushManager.subscribe.mockClear();
  Object.defineProperty(navigator, "serviceWorker", { value: { register: async () => ({ pushManager }) }, configurable: true });
  vi.stubGlobal("PushManager", class {});
  vi.stubGlobal("Notification", { permission: "default" });
});
afterEach(() => {
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, "serviceWorker");
  Reflect.deleteProperty(navigator, "standalone");
});

async function show(alerts: Alerts = OFF, opened = true) {
  const base = aHost();
  const at = aMacWith(base);
  at.mac.alerts = answered(alerts);
  at.mac.list = listed(alerts.on ? "On" : "Off");
  const query: Record<string, string> = opened ? { project: PROJECT, key: "door.alerts" } : {};
  const shown = await showScreen(settings, "settings", { query, host: { ...base, reader: at.reader, sender: at.sender } });
  await act(settled);
  return { at, ...shown };
}
const tap = async (name: string | RegExp) => {
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name }));
    await settled();
    await settled();
  });
};
const sheet = () => within(screen.getByRole("dialog"));
const row = () => screen.getByRole("button", { name: /^Alerts on this device/ });

describe("the alerts of this device", () => {
  it("say in their row how they stand, and open a sheet of their own", async () => {
    await show(OFF, false);
    expect(row().textContent).toMatch(/^Alerts on this device.*Off$/);
    await tap(/^Alerts on this device/);
    expect(new URLSearchParams(window.location.search).get("key")).toBe("door.alerts");
    expect(sheet().getByRole("heading", { name: "Alerts on this device" })).toBeTruthy();
    expect(sheet().getByText("On this device")).toBeTruthy();
    expect(sheet().getByText("Your calls, and what the lines report. Never for an inspection.")).toBeTruthy();
    expect(sheet().getByText("They are off.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Send a test alert" })).toBeNull();
  });
  it("are turned on in the tap, and the row says so", async () => {
    const { at } = await show();
    at.mac.alertsOn = () => {
      [at.mac.alerts, at.mac.list] = [answered(ON), listed("On")];
      return answered(ON);
    };
    act(() => fireEvent.click(sheet().getByRole("button", { name: "Turn them on" })));
    // Before anything was waited for.
    expect(pushManager.subscribe).toHaveBeenCalledTimes(1);
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    await act(async () => (await settled(), await settled()));
    expect(bodies(at, "/alerts")).toEqual([{ endpoint: ENDPOINT, p256dh: "cA", auth: "YQ" }]);
    expect(sheet().getByText("They are on.")).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("Turn them off");
    await waitFor(() => expect(screen.getByRole("button", { name: /^Alerts on this device/, hidden: true }).textContent).toMatch(/On$/));
  });
  it("send a test, and say where it is, or why it did not go", async () => {
    endpoint = ENDPOINT;
    const { at } = await show(ON);
    at.mac.alertsTest = () => answered(ON);
    await tap("Send a test alert");
    expect(sheet().getByText("Sent. It should be here in a moment.")).toBeTruthy();
    at.mac.alertsTest = () => refused("It did not go. The service that brings alerts did not answer.");
    await tap("Send a test alert");
    expect(sheet().getByText("It did not go. The service that brings alerts did not answer.")).toBeTruthy();
    expect(sheet().queryByText(/^Sent/)).toBeNull();
  });
  it("say after a test that the device was dropped, and the row and the button say so too", async () => {
    endpoint = ENDPOINT;
    const { at } = await show(ON);
    at.mac.alertsTest = () => {
      [at.mac.alerts, at.mac.list] = [answered(lost), listed("Off")];
      return refused("It did not go, since this device was dropped. Turn them on again.");
    };
    await tap("Send a test alert");
    expect(sheet().getByText(lost.says)).toBeTruthy();
    expect(sheet().getByText("It did not go, since this device was dropped. Turn them on again.")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Turn them on" })).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Send a test alert" })).toBeNull();
    await waitFor(() => expect(screen.getByRole("button", { name: /^Alerts on this device/, hidden: true }).textContent).toMatch(/Off$/));
  });
  it("that are on say that this Mac can send none, in the place of the test", async () => {
    endpoint = ENDPOINT;
    await show(unable);
    expect(sheet().getByText("They are on, but this Mac can send none now.")).toBeTruthy();
    expect(sheet().getByText("This Mac cannot send alerts: a part they need is missing there. To see which, run on the Mac: invariant doctor.")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Turn them off" })).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Send a test alert" })).toBeNull();
  });
  it("are not said to be let go of by a browser that cannot tell over plain HTTP", async () => {
    Reflect.deleteProperty(navigator, "serviceWorker");
    await show(plainOn);
    expect(sheet().queryByText(/^This browser has let go/)).toBeNull();
    expect(sheet().getByText(plainOn.says)).toBeTruthy();
    expect(sheet().getByText("This page has no secure connection, so alerts cannot be turned on from here.")).toBeTruthy();
  });
  it("are not shown as they were once they cannot be read", async () => {
    endpoint = ENDPOINT;
    const { at } = await show(ON);
    at.mac.alerts = refused("What the Mac keeps of the alerts cannot be read. Look at it on the Mac.");
    await act(() => at.clock.pass(5000));
    expect(sheet().getByRole("status").textContent).toBe("What the Mac keeps of the alerts cannot be read. Look at it on the Mac.");
    expect(sheet().queryByText("They are on.")).toBeNull();
  });
  it("are turned off", async () => {
    endpoint = ENDPOINT;
    const { at } = await show(ON);
    at.mac.alertsOff = () => ((at.mac.alerts = answered(OFF)), answered(OFF));
    await tap("Turn them off");
    expect(bodies(at, "/alerts/off")).toEqual([{ endpoint: ENDPOINT }]);
    expect(endpoint).toBeNull();
    expect(sheet().getByRole("button", { name: "Turn them on" })).toBeTruthy();
  });
  it("say that they were lost, or that the last one did not arrive", async () => {
    const { unmount } = await show(lost);
    expect(sheet().getByText("They were lost: this device was dropped by the service that brings them.")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Turn them on" })).toBeTruthy();
    unmount();
    endpoint = ENDPOINT;
    await show(failing);
    expect(sheet().getByText("They are on, but the last one did not arrive. What the Mac wrote down: “the service did not answer”.")).toBeTruthy();
  });
  it("were let go of by the browser, and can be turned on again", async () => {
    await show(ON);
    expect(sheet().getByText("This browser has let go of them, so none arrive here.")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Turn them on" })).toBeTruthy();
  });
  it("cannot be had, and the reason stands in the button's place", async () => {
    const { unmount } = await show(plain);
    expect(sheet().getByText("This page has no secure connection, so alerts cannot be turned on from here.")).toBeTruthy();
    expect(sheet().getAllByRole("button")).toEqual([sheet().getByRole("button", { name: "Close" })]);
    unmount();
    vi.stubGlobal("Notification", { permission: "denied" });
    const second = await show();
    expect(sheet().getByText(/^They were refused in the settings of this device\./)).toBeTruthy();
    second.unmount();
    vi.stubGlobal("PushManager", undefined);
    const third = await show();
    expect(sheet().getByText("This browser knows no alerts. Open Oracle in another browser to have them.")).toBeTruthy();
    third.unmount();
    Object.defineProperty(navigator, "standalone", { value: false, configurable: true });
    await show();
    expect(sheet().getByText(/^Put Oracle on the home screen first/)).toBeTruthy();
  });
  it("say why nothing came of a tap", async () => {
    const { at } = await show();
    refusal = new DOMException("no", "NotAllowedError");
    await tap("Turn them on");
    expect(sheet().getByText("They were not allowed, so nothing is changed.")).toBeTruthy();
    refusal = new DOMException("no", "AbortError");
    await tap("Turn them on");
    expect(sheet().getByText("This browser could not turn them on. Try again.")).toBeTruthy();
    refusal = null;
    await tap("Turn them on");
    expect(sheet().getByText("The Mac did not answer. Try again.")).toBeTruthy();
    expect(at.busy.held()).toBe(false);
  });
  it("say that they are being looked at, and that the Mac did not answer", async () => {
    const base = aHost();
    const at = aMacWith(base);
    at.mac.alerts = UNREACHED;
    await showScreen(settings, "settings", { query: { project: PROJECT, key: "door.alerts" }, host: { ...base, reader: at.reader } });
    expect(sheet().getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
    at.mac.alerts = answered(OFF);
    await act(() => at.clock.pass(10_000));
    await tap("Close");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});
