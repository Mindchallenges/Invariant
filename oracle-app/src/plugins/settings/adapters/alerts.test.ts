import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createBrowserAlerts } from "./alerts";

const subscriptionOf = (endpoint: string) => ({
  endpoint,
  unsubscribe: vi.fn(async () => true),
  toJSON: () => ({ endpoint, keys: { p256dh: "cA", auth: "YQ" } }),
});
type Subscribed = ReturnType<typeof subscriptionOf>;

let held: Subscribed | null = null;
let asked: unknown[] = [];
let refusals: Error[] = [];
const register = vi.fn();

const pushManager = {
  getSubscription: async () => held,
  subscribe: vi.fn(async (options: unknown) => {
    asked.push(options);
    const refusal = refusals.shift();
    if (refusal !== undefined) throw refusal;
    held = subscriptionOf("https://push.example/new");
    return held;
  }),
};

const has = (worker: unknown) => Object.defineProperty(navigator, "serviceWorker", { value: worker, configurable: true });

beforeEach(() => {
  [held, asked, refusals] = [null, [], []];
  register.mockReset().mockResolvedValue({ pushManager });
  has({ register });
  vi.stubGlobal("PushManager", class {});
  vi.stubGlobal("Notification", { permission: "default" });
});
afterEach(() => {
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, "serviceWorker");
  Reflect.deleteProperty(navigator, "standalone");
});

describe("what this browser says of its alerts", () => {
  it("is what it has now, by the worker of the whole page", async () => {
    const alerts = createBrowserAlerts();
    expect(await alerts.look()).toEqual({ why: null, endpoint: null });
    held = subscriptionOf("https://push.example/old");
    expect(await alerts.look()).toEqual({ why: null, endpoint: "https://push.example/old" });
    expect(register.mock.calls).toEqual([["/sw.js"]]);
  });
  it("is that it knows none, or wants the page on the home screen first", async () => {
    vi.stubGlobal("PushManager", undefined);
    expect(await createBrowserAlerts().look()).toEqual({ why: "unknown", endpoint: null });
    Object.defineProperty(navigator, "standalone", { value: false, configurable: true });
    expect(await createBrowserAlerts().look()).toEqual({ why: "home-screen", endpoint: null });
    Reflect.deleteProperty(navigator, "serviceWorker");
    Object.defineProperty(navigator, "standalone", { value: true, configurable: true });
    expect(await createBrowserAlerts().look()).toEqual({ why: "unknown", endpoint: null });
  });
  it("is that they were refused in the device's settings", async () => {
    vi.stubGlobal("Notification", { permission: "denied" });
    expect(await createBrowserAlerts().look()).toEqual({ why: "refused", endpoint: null });
  });
  it("is that it knows none where the worker does not come, and it is tried again", async () => {
    register.mockRejectedValueOnce(new Error("no worker"));
    const alerts = createBrowserAlerts();
    expect(await alerts.look()).toEqual({ why: "unknown", endpoint: null });
    expect(await alerts.look()).toEqual({ why: null, endpoint: null });
  });
});

describe("turning them on in the browser", () => {
  it("asks at once, in the tap, with the Mac's key", async () => {
    const alerts = createBrowserAlerts();
    await alerts.look();
    const given = alerts.turnOn("AQID_-8");
    expect(asked).toEqual([{ userVisibleOnly: true, applicationServerKey: new Uint8Array([1, 2, 3, 255, 239]) }]);
    expect(await given).toEqual({ endpoint: "https://push.example/new", p256dh: "cA", auth: "YQ" });
  });
  it("renews one that was made with an older key", async () => {
    const alerts = createBrowserAlerts();
    await alerts.look();
    const old = subscriptionOf("https://push.example/old");
    held = old;
    refusals = [new DOMException("another key", "InvalidStateError")];
    expect(await alerts.turnOn("AQID")).toMatchObject({ endpoint: "https://push.example/new" });
    expect(old.unsubscribe).toHaveBeenCalled();
    expect(asked).toHaveLength(2);
  });
  it("says that they were refused, and that it could not", async () => {
    const alerts = createBrowserAlerts();
    expect(await alerts.turnOn("AQID")).toBe("failed");
    await alerts.look();
    refusals = [new DOMException("no", "NotAllowedError")];
    expect(await alerts.turnOn("AQID")).toBe("refused");
    refusals = [new DOMException("no", "AbortError")];
    expect(await alerts.turnOn("AQID")).toBe("failed");
    expect(await alerts.turnOn("!")).toBe("failed");
  });
  it("says that it could not where it gives no keys", async () => {
    const alerts = createBrowserAlerts();
    await alerts.look();
    pushManager.subscribe.mockResolvedValueOnce({ ...subscriptionOf("https://push.example/bare"), toJSON: () => ({ endpoint: "x" }) } as never);
    expect(await alerts.turnOn("AQID")).toBe("failed");
  });
});

describe("turning them off in the browser", () => {
  it("lets go of what it has, and of nothing where it has none", async () => {
    const alerts = createBrowserAlerts();
    await alerts.turnOff();
    await alerts.look();
    await alerts.turnOff();
    const old = subscriptionOf("https://push.example/old");
    held = old;
    await alerts.turnOff();
    expect(old.unsubscribe).toHaveBeenCalledTimes(1);
  });
  it("is no failure where the browser does not let go: the Mac sends nothing any more", async () => {
    const alerts = createBrowserAlerts();
    await alerts.look();
    held = { ...subscriptionOf("https://push.example/old"), unsubscribe: vi.fn(async () => Promise.reject(new Error("no"))) };
    await expect(alerts.turnOff()).resolves.toBeUndefined();
  });
});
