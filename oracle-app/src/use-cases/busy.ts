import type { Cancel } from "./ports";

/**
 * What must not be interrupted: a text half typed, a signature under way.
 *
 * Whoever does such a thing holds this for as long as it lasts, and the app
 * does not load itself again meanwhile.
 */
export interface Busy {
  hold(): Cancel;
  held(): boolean;
}

export function createBusy(): Busy {
  const holds = new Set<symbol>();
  return {
    hold() {
      const mine = Symbol("hold");
      holds.add(mine);
      return () => void holds.delete(mine);
    },
    held: () => holds.size > 0,
  };
}
