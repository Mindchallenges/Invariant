import type { Subscription } from "../entities/contract";

/** Why a browser gives no alerts: they were refused in the device's settings, the page has to
 * be opened from the home screen first, or it knows none. */
export type NoAlerts = "refused" | "home-screen" | "unknown";

/** How they stand in this browser, which the Mac cannot know. */
export interface AlertsHere {
  readonly why: NoAlerts | null;
  /** Where the Mac's alerts for it go, or null while it has none. */
  readonly endpoint: string | null;
}

/** The browser's own alerts (an Adapter's port, docs/guidelines/patterns, gof.adapter). */
export interface BrowserAlerts {
  /** How they stand. It also makes ready what `turnOn` needs, so it comes first. */
  look(): Promise<AlertsHere>;
  /**
   * Asks at once. A browser allows it only inside the tap, so nothing may be
   * waited for between the tap and this.
   *
   * @param key the Mac's, as base64url text
   */
  turnOn(key: string): Promise<Subscription | "refused" | "failed">;
  turnOff(): Promise<void>;
}
