import type { Subscription } from "../entities/contract";
import type { AlertsHere, BrowserAlerts, NoAlerts } from "../use-cases/ports";

/** The worker of the whole page, today's too: a device that has its alerts by one has them by the other. */
const WORKER = "/sw.js";

const none = (why: NoAlerts): AlertsHere => ({ why, endpoint: null });

function bytesOf(key: string): Uint8Array<ArrayBuffer> {
  const plain = atob(key.replaceAll("-", "+").replaceAll("_", "/"));
  return Uint8Array.from(plain, (letter) => letter.charCodeAt(0));
}

/** Null where it has no keys: nothing could be sent to it. */
function givenBy(made: PushSubscription): Subscription | null {
  const { endpoint, keys: { p256dh, auth } = {} } = made.toJSON();
  return endpoint && p256dh && auth ? { endpoint, p256dh, auth } : null;
}

const isNamed = (error: unknown, name: string) => (error as Partial<Error> | null)?.name === name;

/** For one with another Mac's key, or an older one: the browser wants it gone first. The user allowed them already. */
async function anew(alerts: PushManager, options: PushSubscriptionOptionsInit): Promise<PushSubscription> {
  await (await alerts.getSubscription())?.unsubscribe();
  return alerts.subscribe(options);
}

export function createBrowserAlerts(): BrowserAlerts {
  let alerts: PushManager | null = null;

  return {
    async look() {
      // Left out by a browser on a page that came over plain HTTP.
      const worker = "serviceWorker" in navigator ? navigator.serviceWorker : undefined;
      if (worker === undefined || typeof PushManager === "undefined") {
        // Said only by a device that has them for a page on its home screen, and for no other.
        return none((navigator as { standalone?: boolean }).standalone === false ? "home-screen" : "unknown");
      }
      if (typeof Notification !== "undefined" && Notification.permission === "denied") return none("refused");
      try {
        alerts ??= (await worker.register(WORKER)).pushManager;
        return { why: null, endpoint: (await alerts.getSubscription())?.endpoint ?? null };
      } catch {
        return none("unknown");
      }
    },

    async turnOn(key) {
      const asked = alerts;
      if (asked === null) return "failed";
      try {
        const options = { userVisibleOnly: true, applicationServerKey: bytesOf(key) };
        const made = await asked.subscribe(options).catch((error: unknown) => {
          if (isNamed(error, "InvalidStateError")) return anew(asked, options);
          throw error;
        });
        return givenBy(made) ?? "failed";
      } catch (error) {
        return isNamed(error, "NotAllowedError") ? "refused" : "failed";
      }
    },

    async turnOff() {
      try {
        await (await alerts?.getSubscription())?.unsubscribe();
      } catch {
        // The Mac was told already and sends nothing here any more.
      }
    },
  };
}
