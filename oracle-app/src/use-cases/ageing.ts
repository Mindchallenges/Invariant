import type { PollState } from "../entities/poll";
import { type Poll, runningPolls } from "./poll";
import type { Cancel } from "./ports";
import { shut } from "./shut";
import { createWatched } from "./watched";

/**
 * How old the open page is, for the header: as old as the oldest of all that is read again and again
 * on it, by the Mac's own word for each (DEC_ADR_050_D3). What the Mac says of itself is one of them and
 * rests on no read of the machine, so alone it would call a screen new that shows an earlier one.
 *
 * It is the state of one figure and names no pattern.
 */
export interface Ageing<T> {
  /** What `own` says, with the age of the page. */
  state(): PollState<T>;
  watch(changed: () => void): Cancel;
}

export function createAgeing<T>(own: Poll<T>): Ageing<T> {
  const told = (): PollState<T> => {
    const now = own.state();
    if (now.readAt === null) return now;
    const others = runningPolls.get().flatMap((poll) => poll.state().readAt ?? []);
    return { ...now, readAt: Math.min(now.readAt, ...others) };
  };
  const state = createWatched(told());
  runningPolls.watch(() => state.set(told()));
  return { state: state.get, watch: state.watch };
}

/**
 * Something that is drawn beside a poll's answer, from the memory, and is older than that. It
 * counts in the page's age from when it is said until null is: it was read again, or its screen
 * was closed. It names no pattern: it puts one figure on the list of what is counted.
 *
 * @param letGo takes it off the screen: the Mac speaks to this page no more
 */
export function createOlder(letGo: () => void): (readAt: number | null) => void {
  let readAt: number | null = null;
  let unhear: Cancel | null = null;
  const mine = { state: () => ({ readAt }) };
  return (from) => {
    readAt = from;
    unhear?.();
    unhear = from === null ? null : shut.watch(letGo);
    const others = runningPolls.get().filter((one) => one !== mine);
    runningPolls.set(from === null ? others : [...others, mine]);
  };
}
