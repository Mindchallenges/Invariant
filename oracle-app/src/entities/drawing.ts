/**
 * A drawing in its frame, as values (ADR-045 I21).
 *
 * The frame is not trusted. All that is taken from it is two numbers between
 * two bounds, or that it drew nothing.
 */
export interface DrawnSize {
  readonly width: number;
  readonly height: number;
}

/** Why a drawing is shown as its source: too long, not readable, or no answer. */
export type DrawingFault = "long" | "unreadable" | "slow";

export const DRAWING = {
  letters: 20_000,
  lines: 400,
  smallest: 40,
  largest: 4000,
  /** Milliseconds a frame may take, once it is there. */
  patience: 5000,
  /** Frames alive at once: each has a library of its own in memory. */
  alive: 3,
} as const;

export function isTooLong(source: string): boolean {
  return source.length > DRAWING.letters || source.split("\n").length > DRAWING.lines;
}

const within = (value: unknown): number | null =>
  typeof value === "number" && Number.isFinite(value)
    ? Math.min(DRAWING.largest, Math.max(DRAWING.smallest, Math.round(value)))
    : null;

/** What a frame said, or "unreadable" for anything that is not two numbers. */
export function saidBy(message: unknown): DrawnSize | "unreadable" {
  if (typeof message !== "object" || message === null) return "unreadable";
  const { width, height } = message as Record<string, unknown>;
  const [wide, high] = [within(width), within(height)];
  return wide === null || high === null ? "unreadable" : { width: wide, height: high };
}
