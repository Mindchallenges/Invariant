import { type Answer, type Cancel, type Clock, type Problem, createPoll, createWatched } from "../../../sdk/use-cases";

/** Milliseconds between two tries where nobody answers. */
export const TRY = 5000;

/** Why something sent came to nothing. `not-arrived`: nobody answered, and the Mac knows of none. */
export interface NotArrived {
  readonly kind: "not-arrived";
}
export const NOT_ARRIVED: NotArrived = { kind: "not-arrived" };

export interface Read<T> {
  /** As the Mac last said it; null before that. */
  readonly data: T | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
}

/**
 * What is read again and again and also comes back as the answer to what is sent.
 * Whichever is newer counts: a read that began before an answer came is thrown away.
 */
export interface Newest<T> {
  state(): Read<T>;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** The Mac said this as the answer to something sent. */
  took(data: T): void;
  /** Asks until the Mac says how it stands; null where it refuses to say, or nobody looks any more. */
  sure(): Promise<T | null>;
}

export function createNewest<T>(read: () => Promise<Answer<T>>, clock: Clock): Newest<T> {
  const state = createWatched<Read<T>>({ data: null, problem: null });
  /** Counts the answers to what was sent. */
  let answers = 0;
  let running = false;

  const poll = createPoll(async () => {
    for (;;) {
      const before = answers;
      const answer = await read();
      if (before === answers) return answer;
    }
  }, clock);
  poll.watch(() => {
    const { data, problem } = poll.state();
    // After a failure the poll still has what it read before the last answer.
    state.set(problem === null ? { data, problem } : { ...state.get(), problem });
  });

  function took(data: T): void {
    answers += 1;
    state.set({ data, problem: null });
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      poll.start();
    },
    stop() {
      running = false;
      poll.stop();
    },
    wake: poll.wake,
    took,
    async sure() {
      while (running) {
        const answer = await read();
        if (answer.ok) {
          took(answer.data);
          return answer.data;
        }
        const { problem } = answer;
        if (problem.kind === "refused" || problem.kind === "unpaired") {
          state.set({ ...state.get(), problem });
          return null;
        }
        await new Promise<void>((go) => void clock.after(TRY, go));
      }
      return null;
    },
  };
}
