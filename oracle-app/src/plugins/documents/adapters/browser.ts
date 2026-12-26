import type { Front, Steps } from "../use-cases/ports";

/** Under what name a step of the history keeps how far down it was. */
const DOWN = "oracleLibraryDown";

export const browserSteps: Steps = {
  // Beside what the router keeps in the same step, which it needs to come back.
  keep: (down) => window.history.replaceState({ ...window.history.state, [DOWN]: down }, ""),
  kept() {
    const down: unknown = window.history.state?.[DOWN];
    return typeof down === "number" ? down : null;
  },
};

export const browserFront: Front = {
  is: () => document.visibilityState === "visible",
};

/** A name nobody else has. Not `randomUUID`, which a page has over HTTPS alone. */
export const browserName = (): string =>
  [...crypto.getRandomValues(new Uint8Array(16))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
