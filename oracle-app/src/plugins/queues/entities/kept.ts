import type { End, Line, Stop, Stops } from "./contract";
import type { Side } from "./geometry";

/** The stops of a line that are drawn: the newest answer's, and what was loaded around them. */
export type Shown = Pick<Line, "past" | "now" | "next" | "earlier" | "later">;

export function middleOf({ past, now, next, earlier, later }: Shown): Shown {
  return { past, now, next, earlier, later };
}

/** What is left beyond the stops of one side. */
export const atEnd = (shown: Shown, side: Side): End | null => (side === "past" ? shown.earlier : shown.later);

const keysOf = ({ past, now, next }: Pick<Shown, "past" | "now" | "next">): ReadonlySet<string> => new Set([...past, ...now, ...next].map(({ key }) => key));

/** With more stops at one end. One that stands on the line already stays where the line has it. */
export function withMore(shown: Shown, side: Side, { stops: read, end }: Stops): Shown {
  const there = keysOf(shown);
  const stops = read.filter(({ key }) => !there.has(key));
  return side === "past"
    ? { ...shown, past: [...stops, ...shown.past], earlier: end }
    : { ...shown, next: [...shown.next, ...stops], later: end };
}

/**
 * A new answer, with what was loaded around the last one. The two meet at the
 * answer's outermost stop. Where the last drawing has no such stop, or the
 * answer has the whole side, what was loaded is let go.
 */
export function joined(line: Shown, last: Shown | null): Shown {
  if (last === null) return middleOf(line);
  const { past, now, next } = line;
  const there = keysOf(line);
  const beyond = (loaded: readonly Stop[]) => loaded.filter(({ key }) => !there.has(key));

  const first = line.earlier === null ? -1 : last.past.findIndex(({ key }) => key === past[0]?.key);
  const outer = line.later === null ? -1 : last.next.findIndex(({ key }) => key === next.at(-1)?.key);
  return {
    now,
    ...(first < 0
      ? { past, earlier: line.earlier }
      : { past: [...beyond(last.past.slice(0, first)), ...past], earlier: first === 0 ? line.earlier : last.earlier }),
    ...(outer < 0 || outer === last.next.length - 1
      ? { next, later: line.later }
      : { next: [...next, ...beyond(last.next.slice(outer + 1))], later: last.later }),
  };
}

/** How many tasks these stops stand for. */
export const tasksIn = (stops: readonly Stop[]): number => stops.reduce((sum, { count }) => sum + count, 0);

/** Only the last few finished ones, and how many more tasks are loaded than are drawn then. */
export function lately(shown: Shown, most: number): { readonly shown: Shown; readonly hidden: number } {
  if (shown.past.length <= most) return { shown, hidden: 0 };
  const from = shown.past.length - most;
  return { shown: { ...shown, past: shown.past.slice(from) }, hidden: tasksIn(shown.past.slice(0, from)) };
}
