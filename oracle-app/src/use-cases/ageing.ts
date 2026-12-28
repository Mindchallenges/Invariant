import type { PollState } from "../entities/poll";
import { type Poll, runningPolls } from "./poll";
import type { Cancel } from "./ports";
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
