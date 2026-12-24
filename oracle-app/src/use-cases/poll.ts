import { type Answer, failed } from "../entities/answer";
import { UNREAD, type PollState, after, pauseAfter } from "../entities/poll";
import type { Cancel, Clock } from "./ports";
import { createWatched } from "./watched";

/**
 * Reading again and again, handed to the screens as an Observer
 * (docs/guidelines/patterns, gof.observer): a screen watches the state and
 * never asks for it, so ten screens cost one read.
 */
export interface Poll<T> {
  state(): PollState<T>;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  /** Read now, not at the end of a pause: the page was looked at again. */
  wake(): Promise<void>;
}

export function createPoll<T>(read: () => Promise<Answer<T>>, clock: Clock): Poll<T> {
  const state = createWatched<PollState<T>>(UNREAD);
  let running = false;
  let next: Cancel | null = null;
  let reading: Promise<void> | null = null;

  async function readOnce(): Promise<void> {
    // The port answers problems as values. One that throws all the same must
    // not end the loop: a page that stopped trying looks like a quiet Mac.
    const answer = await read().catch(() => failed({ kind: "unreached" }));
    reading = null;
    const now = after(state.get(), answer, clock.now());
    if (running) next = clock.after(pauseAfter(now.failures) * 1000, () => void look());
    state.set(now);
  }

  function look(): Promise<void> {
    next?.();
    next = null;
    reading ??= readOnce();
    return reading;
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      if (running) return;
      running = true;
      void look();
    },
    stop() {
      running = false;
      next?.();
      next = null;
    },
    wake: () => (running ? look() : Promise.resolve()),
  };
}
