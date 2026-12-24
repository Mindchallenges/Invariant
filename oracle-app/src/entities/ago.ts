/** How long ago something was, in the one unit a reader would use for it. */
export interface Ago {
  readonly count: number;
  readonly unit: "now" | "minute" | "hour" | "day";
}

const UNITS = [
  ["day", 86_400],
  ["hour", 3600],
  ["minute", 60],
] as const;

/**
 * @param since seconds since 1970, by the Mac's clock
 * @param now milliseconds since 1970, by this device's
 */
export function agoOf(since: number, now: number): Ago {
  const seconds = now / 1000 - since;
  for (const [unit, length] of UNITS) {
    if (seconds >= length) return { count: Math.floor(seconds / length), unit };
  }
  // Also where this device's clock is behind the Mac's: never "in 2 minutes".
  return { count: 0, unit: "now" };
}
