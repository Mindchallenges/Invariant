import type { Problem } from "./answer";

/** What was last answered to one question, and from when that is, in milliseconds. */
export interface Last<T> {
  readonly data: T;
  readonly readAt: number;
}

/** For how long an answer may be drawn again, and how many are kept (DEC_ADR_050_D10). */
export const KEPT = {
  /** Seconds. A visit to the app is shorter; after that it is more often wrong than right. */
  longest: 600,
  most: 20,
} as const;

/** Whether it may be drawn at `now`. One from later than that is as old as nobody knows: the clock was set back. */
export function isDrawable({ readAt }: Pick<Last<unknown>, "readAt">, now: number): boolean {
  const age = (now - readAt) / 1000;
  return age >= 0 && age <= KEPT.longest;
}

/** From when on it may be drawn no more. */
export const goneAt = ({ readAt }: Pick<Last<unknown>, "readAt">): number => readAt + KEPT.longest * 1000 + 1;

/** Nobody answered, which says nothing about what was answered before. Every other problem does. */
export const isSilence = ({ kind }: Problem): boolean => kind === "unreached";

/** The Mac speaks to this page no more, or not here: nothing it said before may stand as said by it. */
export const isShut = ({ kind }: Problem): boolean => kind === "unpaired" || kind === "moved" || kind === "other-version";
