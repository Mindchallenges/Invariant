import { type Cancel, type Clock, type Poll, type Reader, createPoll, createWatched } from "../../../sdk/use-cases";
import { type Leftovers, getLeftovers } from "../entities/contract";
import type { Presence } from "./presence";

/**
 * The tasks, conversations and folders that stayed behind, read again and again while
 * somebody looks. What agents said last goes from the page with the rest of it once
 * nobody has looked for a minute (DEC_ADR_029_D24).
 */
export type LeftBehind = Poll<Leftovers>;

interface LeftBehindParts {
  readonly reader: Reader;
  readonly clock: Clock;
  readonly presence: Presence;
}

export function createLeftovers({ reader, clock, presence }: LeftBehindParts): LeftBehind {
  const createReading = () => createPoll(() => reader.read(getLeftovers), clock);
  /** It holds the texts, so it goes with them and another takes its place. */
  let poll = createReading();
  const state = createWatched(poll.state());
  const follow = () => poll.watch(() => state.set(poll.state()));
  let unfollow = follow();
  let leave: Cancel | null = null;

  const rest = () => poll.stop();
  const go = () => {
    if (presence.isHere()) poll.start();
  };
  function letGo(): void {
    unfollow();
    poll = createReading();
    unfollow = follow();
    state.set(poll.state());
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      leave ??= presence.watch({ left: rest, letGo, back: go });
      go();
    },
    stop() {
      leave?.();
      leave = null;
      rest();
    },
    wake: () => poll.wake(),
  };
}
