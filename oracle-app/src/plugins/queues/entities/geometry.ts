/** What is left to work out of a line the browser scrolls (ADR-045 I6): numbers in, numbers out. */

/** What lies behind now, and what is to come. The engine's words for the two sides of a line. */
export type Side = "past" | "next";

/** Finished stops in view before now. A width of six stops is no phone. */
const BEFORE = { narrow: 1, wide: 3 } as const;
const WIDE = 6;
/** Stops before an end at which more is asked for. */
const NEAR = 4;
/** Browsers keep an offset in parts of a pixel, and say the whole width without them. */
const SLACK = 2;

/** The offset at which now is in view. `ahead` is how many stand before it. */
export function opensAt(ahead: number, spacing: number, width: number): number {
  const before = width < WIDE * spacing ? BEFORE.narrow : BEFORE.wide;
  return Math.max(0, (ahead - before) * spacing);
}

/** Whether a line stands where it opens, or as near to it as it can. */
export function isAt(offset: number, opens: number, farthest: number): boolean {
  return Math.abs(offset - Math.min(opens, farthest)) <= SLACK;
}

export interface Seen {
  readonly offset: number;
  readonly width: number;
  readonly whole: number;
  readonly spacing: number;
}

/** The ends the reader is near by now. */
export function nearEnds({ offset, width, whole, spacing }: Seen): readonly Side[] {
  const near = NEAR * spacing;
  return [
    ...(offset < near ? (["past"] as const) : []),
    ...(whole - offset - width < near ? (["next"] as const) : []),
  ];
}

/** The stop a reader is held at: the one they saw, else the nearest to it that is still there. */
export function nearestOf(before: readonly string[], seen: string, there: ReadonlySet<string>): string | null {
  const at = before.indexOf(seen);
  if (at < 0) return null;
  for (let away = 0; away < before.length; away += 1) {
    for (const key of [before[at + away], before[at - away]]) {
      if (key !== undefined && there.has(key)) return key;
    }
  }
  return null;
}
