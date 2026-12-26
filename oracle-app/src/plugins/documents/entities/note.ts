import type { Note, Notes, Sent } from "./contract";

/** Milliseconds between two looks while nothing is on its way, and while something is. */
export const QUIET = 60_000;
const MOVING = 10_000;
/** The same for a message that is being typed: that takes seconds. */
const TYPING = 2000;

/** Whether a note waits for somebody: it was stopped, or the line cannot be written. */
export const isStuck = ({ may, tone }: Note): boolean => may.includes("try") || (tone === "warn" && may.includes("change"));

/** Whether an agent has looked at it already, and no item came of it. */
export const wasLookedAt = ({ may, open }: Note): boolean => !open && may.includes("change");

/**
 * Whether it is on its way to an item: it waits, or an agent sorts it now. One that has an
 * item, or was stopped, may stay as it is for months.
 */
const isMoving = ({ open, item, may, opens }: Note): boolean =>
  open && item === null && !may.includes("try") && (may.includes("change") || opens !== null);

/** Whether what was sent may still arrive. */
export const isGoing = ({ state }: Sent): boolean => state === "held" || state === "queued" || state === "due" || state === "typed";

/** How long until the notes are worth another look, `now` in milliseconds. */
export function pauseOf({ notes, told }: Notes, now: number): number {
  const waits = told.map(({ sent }) => sent).filter(isGoing).map((sent) => {
    if (sent.state === "queued") return MOVING;
    // It goes out as soon as it cannot be undone any more.
    return sent.state === "held" && sent.until !== null ? Math.max(sent.until * 1000 - now, 0) + TYPING / 4 : TYPING;
  });
  return Math.min(QUIET, ...(notes.some(isMoving) ? [MOVING] : []), ...waits);
}
