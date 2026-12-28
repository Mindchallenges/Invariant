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

/**
 * Every poll that runs, from its start to its stop, and told again whenever one of them has another
 * state: an Observer's subject like the polls themselves. It is one for the page and not lent, so that
 * no feature can forget to join it; whatever a screen reads again and again is on it (`ageing.ts`).
 */
export const runningPolls = createWatched<readonly Pick<Poll<unknown>, "state">[]>([]);

export function createPoll<T>(read: () => Promise<Answer<T>>, clock: Clock): Poll<T> {
  const state = createWatched<PollState<T>>(UNREAD);
  let running = false;
  let next: Cancel | null = null;
  let reading: Promise<void> | null = null;

  async function readOnce(): Promise<void> {
    // The port answers problems as values. One that throws all the same must
    // not end the loop: a page that stopped trying looks like a quiet Mac.
    const asked = clock.now();
    const answer = await read().catch(() => failed({ kind: "unreached" }));
    reading = null;
    const now = after(state.get(), answer, asked);
    if (running) next = clock.after(pauseAfter(now.failures) * 1000, () => void look());
    state.set(now);
    if (running) runningPolls.set(runningPolls.get());
  }

  function look(): Promise<void> {
    next?.();
    next = null;
    reading ??= readOnce();
    return reading;
  }

  const mine = { state: state.get };
  return {
    ...mine,
    watch: state.watch,
    start() {
      if (running) return;
      running = true;
      runningPolls.set([...runningPolls.get(), mine]);
      void look();
    },
    stop() {
      running = false;
      runningPolls.set(runningPolls.get().filter((one) => one !== mine));
      next?.();
      next = null;
    },
    wake: () => (running ? look() : Promise.resolve()),
  };
}
