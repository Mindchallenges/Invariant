import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import settings from ".";
import type { DeviceCode, Devices } from "./entities/contract";
import { ALERTS, CHANGES, CODES, DEVICES, PERMISSIONS, PLANS, UNPAIRED, UNREACHED, aMacWith, answered, bodies, refused, settled } from "./tests/a-mac";

const FIRST = "No calls for you here, and nothing changes by itself.";
const SCREENS = ["settings", "devices", "signers"];
/** It works for four minutes and ten seconds more, by the clock of a test. */
const OPEN: DeviceCode = { ...CODES.open, ends: 1250 };
const LINE = PERMISSIONS.newest.permission.line;
/** What the Mac says of a permission, where a test cannot record it. */
const OLD = "This was open for a while. Nothing was removed. Look again.";

async function show(devices: Devices = DEVICES.some, screens = SCREENS) {
  const base = { ...aHost(), installed: { screens, documentBlocks: [], projectSheets: [] } };
  const at = aMacWith(base);
  at.mac.devices = answered(devices);
  at.mac.alerts = answered(ALERTS.off);
  at.mac.devicePlan = ({ act: wanted }) => answered(PLANS[wanted]);
  const { reader, sender, passkey } = at;
  const shown = await showScreen(settings, "devices", { host: { ...base, reader, sender, passkey } });
  await act(settled);
  return { at, ...shown };
}
const quiet = (then: () => unknown) => act(async () => (then(), await settled()));
const tap = (name: string | RegExp) => quiet(() => fireEvent.click(screen.getByRole("button", { name })));
const sheet = () => within(screen.getByRole("dialog"));
const part = (name: string) => within(screen.getByRole("heading", { name }).closest("section")!);
const rows = (name: string) => part(name).getAllByRole("listitem").map((row) => row.textContent);
const everywhere = () => `${document.body.innerHTML} ${JSON.stringify(sessionStorage)} ${JSON.stringify(localStorage)} ${window.location.href}`;

beforeEach(() => sessionStorage.clear());
afterEach(() => vi.unstubAllGlobals());

describe("the trusted devices", () => {
  it("are listed with this one first, then the alerts, the permissions and who can sign", async () => {
    const { host } = await show();
    expect(screen.getByRole("link", { name: /Settings/ })).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Trusted devices and passkeys");
    expect(screen.getByText(FIRST)).toBeTruthy();
    expect(rows("Trusted devices, 4")).toEqual([
      "Ada’s iPhone In your hand now. Trusted since 2 December.Remove: Ada’s iPhone",
      "Ada’s iPad Here a moment ago. Trusted since 20 November.Remove: Ada’s iPad",
      "Mac Last here yesterday. Trusted since 2 December 2025.Remove: Mac",
      "iPad Trusted since 2 November 2025.Remove: iPad",
    ]);
    expect(rows("Standing permissions, 4")).toEqual([
      "Bash(make test) In Billing, from Ada’s iPhone, today.Remove: Bash(make test)",
      "Bash(git status) In Billing, from Ada’s iPad, yesterday.Remove: Bash(git status)",
      "Bash(git push) In Billing, from Ada’s iPad, on 2 December.Remove: Bash(git push)",
      "1 more",
    ]);
    expect(screen.getByText(DEVICES.some.unlisted)).toBeTruthy();
    await tap(/^Who can sign/);
    expect(host.navigation.go).toHaveBeenCalledWith("signers", {});
    expect(screen.getByText("Technical details")).toBeTruthy();
  });
  it("say so where no permission was given, or none can be read", async () => {
    const { unmount } = await show(DEVICES["only-this"]);
    expect(part("Standing permissions").getByText(/^None was given from a device\./)).toBeTruthy();
    expect(part("Trusted devices, 1").getAllByRole("listitem")).toHaveLength(1);
    unmount();
    await show(DEVICES["permissions-unread"]);
    expect(part("Standing permissions").getByText("They cannot be read now. Look at them on the Mac.")).toBeTruthy();
  });
  it("fold the permissions past three", async () => {
    await show();
    await tap("1 more");
    expect(rows("Standing permissions, 4")).toHaveLength(5);
    await tap("Show fewer");
    expect(rows("Standing permissions, 4")).toHaveLength(4);
  });
  it("say who can sign and lead nowhere in an app without that screen", async () => {
    await show(DEVICES.some, ["settings", "devices"]);
    expect(screen.queryByRole("button", { name: /^Who can sign/ })).toBeNull();
    expect(part("Signing").getByText(/1 passkey, Ada’s\. It is done at the Mac\./)).toBeTruthy();
  });
  it("give way to one sentence once this device is not trusted any more", async () => {
    const { at } = await show();
    at.mac.devices = UNPAIRED;
    await act(() => at.clock.pass(5000));
    expect(screen.queryByText(FIRST)).toBeNull();
    // Why stands in the header, so it is not said twice.
    expect(screen.getByText("Oracle is closed here now.")).toBeTruthy();
    expect(screen.queryByText(/not trusted any more/)).toBeNull();
    expect(screen.getByRole("link", { name: "Trust it again" }).getAttribute("href")).toBe("?");
  });
  it("cannot be read: that stands in the first line's place, over what was read before", async () => {
    const UNREAD = "Which devices are trusted cannot be read now. Look at it on the Mac. Until then none can be added or removed here.";
    const { at } = await show();
    at.mac.devices = refused(UNREAD);
    await act(() => at.clock.pass(5000));
    expect(screen.getByText(UNREAD)).toBeTruthy();
    expect(screen.queryByText(FIRST)).toBeNull();
    expect(rows("Trusted devices, 4")).toHaveLength(4);
    expect(screen.getByText("Technical details").closest("details")?.textContent).toContain("invariant oracle web devices");
  });
  it("say so while the Mac does not answer and nothing was read", async () => {
    await showScreen(settings, "devices");
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
  });
});

describe("the alerts of this device", () => {
  const withAlerts = async () => {
    let endpoint: string | null = "https://push.example/one";
    const pushManager = { getSubscription: async () => (endpoint === null ? null : { endpoint, unsubscribe: async () => ((endpoint = null), true) }) };
    Object.defineProperty(navigator, "serviceWorker", { value: { register: async () => ({ pushManager }) }, configurable: true });
    vi.stubGlobal("PushManager", class {});
    vi.stubGlobal("Notification", { permission: "default" });
    const shown = await show();
    shown.at.mac.alerts = answered(ALERTS.on);
    await act(() => shown.at.clock.pass(5000));
    return shown;
  };
  afterEach(() => Reflect.deleteProperty(navigator, "serviceWorker"));

  it("have a row with how they stand, which opens their sheet", async () => {
    const { at } = await show();
    expect(screen.getByRole("button", { name: /^Alerts/ }).textContent).toBe("AlertsYour calls, and what the lines report. Never for an inspection.Off");
    at.mac.alerts = refused("They cannot be read.");
    await act(() => at.clock.pass(5000));
    expect(screen.getByRole("button", { name: /^Alerts/ }).textContent).toContain("Cannot be read");
  });
  it("can be tried while they are on, and the row, the sheet and the button agree once they are off", async () => {
    const { at } = await withAlerts();
    expect(screen.getByRole("button", { name: /^Alerts/ }).textContent).toContain("On");
    at.mac.alertsTest = () => answered(ALERTS.on);
    await tap("Send a test alert");
    expect(screen.getByText("Sent. It should be here in a moment.")).toBeTruthy();
    await tap(/^Alerts/);
    // Said in one place, the one that is open.
    expect(screen.getAllByText("Sent. It should be here in a moment.")).toHaveLength(1);
    at.mac.alertsOff = () => answered(ALERTS.off);
    at.mac.alerts = answered(ALERTS.off);
    await tap("Turn them off");
    await tap("Close");
    expect(screen.getByRole("button", { name: /^Alerts/ }).textContent).toContain("Off");
    expect(screen.queryByRole("button", { name: "Send a test alert" })).toBeNull();
  });
});

describe("trusting one more", () => {
  /** The sheet, with the passkey asked for. */
  const opened = async () => {
    const shown = await show();
    shown.at.mac.apply = () => answered(CHANGES.asks);
    shown.at.mac.change = () => answered(CHANGES.asks);
    await tap("Trust another device");
    return shown;
  };
  const trusted = async (first: () => ReturnType<typeof answered<DeviceCode>> = () => answered(OPEN)) => {
    const shown = await opened();
    shown.at.mac.sign = () => answered(CHANGES.trusted);
    shown.at.mac.code = first;
    await tap("Use my passkey");
    await act(settled);
    return shown;
  };

  it("asks for the passkey first, and says what that device can do then", async () => {
    const { at } = await opened();
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Trust another device?");
    expect(sheet().getByText("You get a link and a code. They work once, for five minutes.")).toBeTruthy();
    const button = sheet().getByRole("button", { name: "Use my passkey" });
    expect(document.getElementById(button.getAttribute("aria-describedby") ?? "")?.textContent).toBe("Be careful. That device can then read every project and talk to its agents.");
    expect(bodies(at, "/devices/plan")).toEqual([{ act: "trust", device: null }]);
    await tap("Go back");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(bodies(at, "decline")).toHaveLength(1);
  });
  it("shows the code, for how long it works, and the link to copy", async () => {
    const { at } = await trusted();
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Open Oracle there");
    expect(sheet().getByText("It works for 4 minutes and 10 seconds more.")).toBeTruthy();
    expect(sheet().getByText("AVR7Y-TBRDE")).toBeTruthy();
    expect(sheet().getByText(OPEN.says)).toBeTruthy();
    expect(sheet().getByText("If you do nothing, the code ends by itself and no device is added.")).toBeTruthy();
    const writeText = vi.fn(async (_: string) => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    await tap("Copy the link");
    expect(writeText).toHaveBeenCalledWith(OPEN.link);
    await act(() => at.clock.pass(10_000));
    expect(sheet().getByText("It works for 4 minutes more.")).toBeTruthy();
    expect(at.busy.held()).toBe(true);
  });
  it("keeps the code nowhere, and shows it no more once it is used", async () => {
    const { at } = await trusted();
    const kept = `${JSON.stringify(sessionStorage)} ${JSON.stringify(localStorage)} ${window.location.href} ${at.kept.read() ?? ""}`;
    expect(kept).not.toMatch(/AVR7Y-TBRDE/);
    at.mac.code = () => answered(CODES.used);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByText(CODES.used.says)).toBeTruthy();
    expect(everywhere()).not.toMatch(/AVR7Y-TBRDE/);
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(at.busy.held()).toBe(false);
  });
  it("shows it no more after the sheet was closed", async () => {
    await trusted();
    await tap("Close");
    expect(everywhere()).not.toMatch(/AVR7Y-TBRDE/);
    await tap("Trust another device");
    expect(sheet().queryByText("AVR7Y-TBRDE")).toBeNull();
    expect(sheet().getByText(/^You get a link and a code\./)).toBeTruthy();
  });
  it("can be stopped, also where it was used a moment before", async () => {
    const { at } = await trusted();
    const late = "It was used already: “iPad” is trusted now. If that is not yours, remove it in the list.";
    at.mac.stopCode = () => UNREACHED;
    await tap("Stop, trust nothing");
    expect(sheet().getByText("AVR7Y-TBRDE")).toBeTruthy();
    expect(sheet().getByText("The Mac did not answer. Try again.")).toBeTruthy();
    at.mac.stopCode = () => answered(CODES["used-before-the-stop"]);
    await tap("Stop, trust nothing");
    expect(bodies(at, "/devices/code/stop")).toEqual([{ turn: PLANS.trust.turn }, { turn: PLANS.trust.turn }]);
    expect(sheet().getByText(late)).toBeTruthy();
    expect(sheet().queryByText("AVR7Y-TBRDE")).toBeNull();
  });
  it("ends at once where it is stopped, and the Mac may not know it any more", async () => {
    const { at, unmount } = await trusted();
    at.mac.stopCode = () => answered(CODES.over);
    await tap("Stop, trust nothing");
    expect(sheet().getByText(CODES.over.says)).toBeTruthy();
    unmount();
    const { at: later } = await trusted();
    later.mac.stopCode = () => refused("This code cannot be shown any more.", 404);
    await tap("Stop, trust nothing");
    expect(sheet().getByText("This code cannot be shown any more.")).toBeTruthy();
    expect(everywhere()).not.toMatch(/AVR7Y-TBRDE/);
  });
  it("has the link marked where a page cannot copy", async () => {
    await trusted();
    vi.stubGlobal("navigator", {});
    await tap("Copy the link");
    expect(window.getSelection()?.toString()).toBe(OPEN.link);
  });
  it("is never said to be over by this device's clock alone", async () => {
    await trusted(() => answered({ ...OPEN, ends: 900 }));
    expect(sheet().getByText("It is about to end.")).toBeTruthy();
    expect(sheet().getByText("AVR7Y-TBRDE")).toBeTruthy();
  });
  it("stays while the Mac does not answer, and says so", async () => {
    const { at } = await trusted();
    at.mac.code = () => UNREACHED;
    await act(() => at.clock.pass(5000));
    expect(sheet().getByText("AVR7Y-TBRDE")).toBeTruthy();
    expect(sheet().getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    at.mac.code = () => answered(CODES.over);
    await act(() => at.clock.pass(10_000));
    expect(sheet().getByText(CODES.over.says)).toBeTruthy();
  });
  it("says that the Mac does not know it any more", async () => {
    const says = "This code cannot be shown any more. If nobody used it, it ends by itself within five minutes.";
    await trusted(() => refused(says, 404) as never);
    expect(sheet().getByText(says)).toBeTruthy();
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("that was not signed or could not be made says so, and begins anew with a tap", async () => {
    const { at } = await opened();
    const none = CHANGES["trust-failed"].says;
    at.mac.sign = () => answered(CHANGES["trust-failed"]);
    await tap("Use my passkey");
    expect(sheet().getByText(none)).toBeTruthy();
    expect(bodies(at, "apply")).toHaveLength(1);
    await tap("Use my passkey");
    expect(bodies(at, "apply")).toHaveLength(2);
    expect(sheet().queryByText(none)).toBeNull();
  });
  it("says that the Mac has no address another device could open", async () => {
    const { at } = await opened();
    at.mac.sign = () => answered(CHANGES["trust-no-address"]);
    await tap("Use my passkey");
    expect(sheet().getByText(CHANGES["trust-no-address"].says)).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Use my passkey" }).disabled).toBe(false);
  });
  it("says how it goes on, and has no way back once it is signed", async () => {
    const { at } = await show();
    at.mac.apply = () => answered(CHANGES.preparing);
    at.mac.change = () => answered(CHANGES.asks);
    await tap("Trust another device");
    expect(sheet().getByText("Getting it ready to sign.")).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    await act(() => at.clock.pass(1000));
    at.mac.sign = () => answered({ ...CHANGES.preparing, says: "Writing it down." });
    await tap("Use my passkey");
    expect(sheet().getByText("Writing it down.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Go back" })).toBeNull();
  });
  it("has the reason and the line for the Mac where no passkey can be asked, and begins nothing", async () => {
    const { at } = await show();
    at.mac.devicePlan = () => answered(PLANS["trust-plain"]);
    await tap("Trust another device");
    expect(sheet().getByText(/^This page has no secure connection/)).toBeTruthy();
    expect(sheet().getByText((_, el) => el?.tagName === "CODE").textContent).toBe("invariant oracle web pair");
    expect(sheet().queryByRole("button", { name: "Use my passkey" })).toBeNull();
    expect(bodies(at, "apply")).toEqual([]);
  });
});

describe("taking a permission back", () => {
  const opened = async () => {
    const shown = await show();
    shown.at.mac.permission = () => answered(PERMISSIONS.newest);
    await tap("Remove: Bash(make test)");
    return shown;
  };
  it("asks first, with the line and what comes of it", async () => {
    const { at } = await opened();
    expect(sheet().getByText("In Billing")).toBeTruthy();
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Ask me again for this?");
    expect(sheet().getByText((_, el) => el?.tagName === "CODE").textContent).toBe(LINE);
    expect(sheet().getByText("The agent asks you again before it runs this line in Billing. If you go back, the permission stays and the agent goes on using it.")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Go back" })).toBeTruthy();
    at.mac.takeBack = () => answered(DEVICES["one-taken-back"]);
    await tap("Remove the permission");
    expect(bodies(at, "/devices/permission/remove")).toEqual([{ id: "p4", nonce: PERMISSIONS.newest.nonce }]);
    expect(sheet().getByText("Removed. The agent asks you again from now on.")).toBeTruthy();
    await tap("Done");
    expect(rows("Standing permissions, 3")).toHaveLength(3);
  });
  it("that was open for a while says so, asked for anew by then", async () => {
    const { at } = await opened();
    at.mac.takeBack = ({ nonce }) => (nonce === PERMISSIONS.newest.nonce ? refused(OLD) : answered(DEVICES.some));
    at.mac.permission = () => answered({ ...PERMISSIONS.newest, nonce: "another" });
    await tap("Remove the permission");
    expect(sheet().getByText(OLD)).toBeTruthy();
    await tap("Remove the permission");
    expect(bodies(at, "/devices/permission/remove")).toEqual([{ id: "p4", nonce: PERMISSIONS.newest.nonce }, { id: "p4", nonce: "another" }]);
    expect(sheet().queryByText(OLD)).toBeNull();
  });
  it("says that it is gone already, before the yes or after it", async () => {
    const { at } = await show();
    const gone = "This permission is not there any more. The agent asks you already.";
    at.mac.permission = () => refused(gone, 404);
    await tap("Remove: Bash(make test)");
    expect(sheet().getByText(gone)).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Remove the permission" })).toBeNull();
    await tap("Done");
    at.mac.permission = () => answered(PERMISSIONS.newest);
    await tap("Remove: Bash(make test)");
    at.mac.takeBack = () => refused(gone, 404);
    await tap("Remove the permission");
    expect(sheet().getByText(gone)).toBeTruthy();
  });
  it("that could not be taken out has the line for the Mac", async () => {
    const { at } = await opened();
    at.mac.takeBack = () => refused("It could not be taken out, so the agent goes on using it. Take it out at the Mac.");
    await tap("Remove the permission");
    expect(sheet().getByText(/^It could not be taken out/)).toBeTruthy();
    expect(sheet().getByText("Technical details").closest("details")?.textContent).toContain("invariant oracle web rules");
    expect(sheet().getByRole("button", { name: "Remove the permission" })).toBeTruthy();
  });
  it("is asked for again by itself while the Mac does not answer", async () => {
    const { at } = await show();
    await tap("Remove: Bash(make test)");
    expect(sheet().getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    at.mac.permission = () => answered(PERMISSIONS.newest);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Remove the permission" }).disabled).toBe(false);
    // Nobody can say whether a yes without an answer arrived, so it is looked at anew.
    await tap("Remove the permission");
    expect(sheet().getByText("The Mac did not answer. Try again.")).toBeTruthy();
  });
});

describe("removing a device", () => {
  it("says that it is out at once, what stays, and that it needs no passkey", async () => {
    const { at } = await show();
    await tap("Remove: Ada’s iPad");
    expect(sheet().getByText("Ada’s iPad")).toBeTruthy();
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Remove this device?");
    expect(sheet().getByText(/^It is out at once: it sees nothing any more and gets no alerts\./)).toBeTruthy();
    expect(sheet().getByText("The 2 permissions it gave stay. You can remove them in the list.")).toBeTruthy();
    expect(sheet().getByText("It makes things safer, so it needs no passkey.")).toBeTruthy();
    at.mac.apply = () => answered(CHANGES.working);
    at.mac.change = () => answered(CHANGES.removed);
    await tap("Remove the device");
    expect(bodies(at, "/devices/plan")).toEqual([{ act: "remove", device: "tablet" }]);
    at.mac.devices = answered(DEVICES["one-less"]);
    await act(() => at.clock.pass(1000));
    expect(sheet().getByText(CHANGES.removed.says)).toBeTruthy();
    await tap("Done");
    expect(rows("Trusted devices, 4").join()).not.toContain("Ada’s iPad Here");
  });
  it("says nothing of permissions of one that gave none, and that they stay where they cannot be read", async () => {
    const { unmount } = await show();
    await tap("Remove: Mac");
    expect(sheet().queryByText(/permission/)).toBeNull();
    unmount();
    await show(DEVICES["permissions-unread"]);
    await tap("Remove: Mac");
    expect(sheet().getByText("What it was always allowed stays.")).toBeTruthy();
  });
  it("that is not in the list any more says so", async () => {
    const { at } = await show();
    at.mac.devicePlan = () => refused("This device is not trusted any more.", 404);
    await tap("Remove: Mac");
    expect(sheet().getByText("This device is not trusted any more.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Remove the device" })).toBeNull();
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("that could not be removed says so, and can be tried again", async () => {
    const { at } = await show();
    at.mac.apply = () => answered(CHANGES["remove-failed"]);
    await tap("Remove: Ada’s iPad");
    await tap("Remove the device");
    expect(sheet().getByText(CHANGES["remove-failed"].says)).toBeTruthy();
    expect(sheet().getByText("Technical details")).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Remove the device" }).disabled).toBe(false);
  });
  it("of the one in hand says that Oracle closes, and takes the Mac's no as done", async () => {
    const { at } = await show();
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText("This device")).toBeTruthy();
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Remove the device in your hand?");
    expect(sheet().getByText("Oracle closes here at once. To see it again you must trust this device anew from another one or the Mac.")).toBeTruthy();
    expect(sheet().getByText(DEVICES.some.devices[0]?.leaves ?? "")).toBeTruthy();
    at.mac.apply = () => answered(CHANGES.working);
    at.mac.change = () => UNPAIRED as never;
    at.mac.devices = UNPAIRED;
    await tap("Remove this device");
    await act(() => at.clock.pass(1000));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getAllByText("Oracle is closed here now.")).toHaveLength(1);
    expect(screen.getByRole("link", { name: "Trust it again" })).toBeTruthy();
  });
  it("of the only one says that the Mac alone can trust it again", async () => {
    await show(DEVICES["only-this"]);
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText("Oracle closes here at once. To see it again you must trust this device anew from the Mac.")).toBeTruthy();
  });
});
