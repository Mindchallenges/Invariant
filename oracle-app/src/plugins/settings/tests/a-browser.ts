import type { Subscription } from "../entities/contract";
import type { AlertsHere, BrowserAlerts } from "../use-cases/ports";

export const GIVEN: Subscription = { endpoint: "https://push.example/one", p256dh: "cA", auth: "YQ" };

/** A browser whose alerts a test moves by hand. */
export function aBrowser(first: AlertsHere = { why: null, endpoint: null }) {
  const asked: string[] = [];
  const browser = {
    here: first,
    gives: GIVEN as Awaited<ReturnType<BrowserAlerts["turnOn"]>>,
    asked,
    look: async () => browser.here,
    async turnOn(key: string) {
      asked.push(`on ${key}`);
      if (typeof browser.gives !== "string") browser.here = { why: null, endpoint: browser.gives.endpoint };
      return browser.gives;
    },
    async turnOff() {
      asked.push("off");
      browser.here = { ...browser.here, endpoint: null };
    },
  };
  return browser satisfies BrowserAlerts;
}
