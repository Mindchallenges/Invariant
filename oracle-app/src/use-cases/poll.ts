import { type Answer, failed } from "../entities/answer";
import { isSilence } from "../entities/last";
import { UNREAD, type PollState, after, pauseAfter } from "../entities/poll";
import type { Cancel, Clock, Repeated } from "./ports";
import { shut } from "./shut";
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

/** As whoever makes one has it: what it asks may become something else while it runs. */
export interface OwnPoll<T> extends Poll<T> {
  /** It asks something else from now on: draws what was last said to that, where it is known. */
  recall(): void;
}

/**
 * What the open page shows and counts in its age: every poll that runs, from its start to its
 * stop, and what is drawn beside one and is older. Told again whenever one of them has another
 * state: an Observer's subject like the polls themselves. It is one for the page and not lent, so that
 * no feature can forget to join it; whatever a screen reads again and again is on it (`ageing.ts`).
 */
export const runningPolls = createWatched<readonly { state(): Pick<PollState<unknown>, "readAt"> }[]>([]);

/**
 * @param asks what is read. Where that remembers what was last said to it (`reader.again`), the
 *   poll begins with it: a screen that is opened again is drawn from it at once, and it is as old
 *   as it was (DEC_ADR_050_D10).
 */
export function createPoll<T>(asks: Repeated<T> | (() => Promise<Answer<T>>), clock: Clock): OwnPoll<T> {
  const { ask, last }: Repeated<T> = typeof asks === "function" ? { ask: asks, last: () => null } : asks;
  const remembers = typeof asks !== "function";
  /** What stands there is from the memory, and the Mac has not said it to this poll. */
  let isFromMemory = false;
  let running = false;
  /** Counts the stops: an answer to what was asked before one is this poll's no more. */
  let turn = 0;
  let next: Cancel | null = null;
  let reading: Promise<void> | null = null;
  let unhear: Cancel | null = null;

  function recalled(): PollState<T> | null {
    const kept = last();
    isFromMemory ||= kept !== null;
    return kept && { ...kept, failures: 0, problem: null };
  }
  const state = createWatched<PollState<T>>(recalled() ?? UNREAD);

  async function readOnce(): Promise<void> {
    const [mine, asked] = [turn, clock.now()];
    // The port answers problems as values. One that throws all the same must
    // not end the loop: a page that stopped trying looks like a quiet Mac.
    const answer = await ask().catch(() => failed({ kind: "unreached" }));
    if (mine !== turn) return;
    reading = null;
    const was = state.get();
    // What nobody but the memory said does not outlive the Mac's word against it.
    const isGone = isFromMemory && !answer.ok && !isSilence(answer.problem);
    if (answer.ok || isGone) isFromMemory = false;
    const now = after(isGone ? { ...UNREAD, failures: was.failures } : was, answer, asked);
    next = clock.after(pauseAfter(now.failures) * 1000, () => void look());
    become(now);
  }

  /** What could be drawn when it was made, or before it was stopped, may be drawn no more by now. */
  function begin(): void {
    const [was, now] = [state.get(), recalled() ?? UNREAD];
    if (now.data !== was.data || now.readAt !== was.readAt || was.problem !== null) state.set(now);
  }

  /** Somebody was told that the Mac speaks to this page no more. Its own read may get no answer at all. */
  function shutOut(): void {
    if (isFromMemory) become({ ...UNREAD, failures: state.get().failures, problem: shut.get() });
  }

  function become(now: PollState<T>): void {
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
      if (remembers) begin();
      runningPolls.set([...runningPolls.get(), mine]);
      unhear = shut.watch(shutOut);
      void look();
    },
    stop() {
      running = false;
      turn += 1;
      reading = null;
      runningPolls.set(runningPolls.get().filter((one) => one !== mine));
      unhear?.();
      unhear = null;
      next?.();
      next = null;
    },
    wake: () => (running ? look() : Promise.resolve()),
    recall() {
      const kept = recalled();
      if (kept !== null) become(kept);
    },
  };
}
