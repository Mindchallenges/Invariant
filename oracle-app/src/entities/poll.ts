import type { Answer, Problem } from "./answer";

/**
 * What reading again and again has come to, and how old it is.
 *
 * The figures are today's page's (`oracle/webpage`, `oracle/watcher`), so the
 * two pages never disagree about when something is stale.
 */
export const FIGURES = {
  /** Seconds between two reads. */
  interval: 5,
  /** The longest pause after failures, in seconds. It never stops trying. */
  longestPause: 60,
  /** Older than this many intervals is stale. */
  staleIntervals: 3,
} as const;

export interface PollState<T> {
  readonly data: T | null;
  /** From when the last good answer is, in milliseconds; null before the first. */
  readonly readAt: number | null;
  /** Failures in a row. */
  readonly failures: number;
  readonly problem: Problem | null;
}

export type Freshness =
  | { readonly kind: "never" }
  | { readonly kind: "live" | "stale"; readonly seconds: number };

export const UNREAD: PollState<never> = { data: null, readAt: null, failures: 0, problem: null };

/**
 * The state after one more answer to what was asked at `asked`. A failure keeps the last good data.
 *
 * It is from when it was asked, less the age the Mac gives its read (DEC_ADR_050_D3): the clocks of the
 * two differ, and the way back, or a phone that slept meanwhile, makes nothing newer.
 */
export function after<T>(state: PollState<T>, answer: Answer<T>, asked: number): PollState<T> {
  if (answer.ok) return { data: answer.data, readAt: asked - (answer.age ?? 0) * 1000, failures: 0, problem: null };
  return { ...state, failures: state.failures + 1, problem: answer.problem };
}

/** Seconds until the next read: longer after each failure, up to the longest. */
export function pauseAfter(failures: number): number {
  if (failures <= 0) return FIGURES.interval;
  return Math.min(FIGURES.interval * 2 ** failures, FIGURES.longestPause);
}

export function freshnessOf(state: PollState<unknown>, now: number): Freshness {
  if (state.readAt === null) return { kind: "never" };
  const age = Math.max(0, (now - state.readAt) / 1000);
  const stale = age > FIGURES.staleIntervals * FIGURES.interval;
  return { kind: stale ? "stale" : "live", seconds: Math.round(age) };
}
