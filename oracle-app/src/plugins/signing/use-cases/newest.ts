import { type Cancel, type Clock, type Problem, type Repeated, createPoll, createWatched } from "../../../sdk/use-cases";

/** Milliseconds between two tries where nobody answers. */
export const TRY = 5000;

/** Why something sent came to nothing. `not-arrived`: nobody answered, and the Mac knows of none. */
export interface NotArrived {
  readonly kind: "not-arrived";
}
export const NOT_ARRIVED: NotArrived = { kind: "not-arrived" };

/** Why nothing was sent: what stands there is from before, and the Mac has not said how it stands now. */
export interface NotLooked {
  readonly kind: "not-looked";
}
export const NOT_LOOKED: NotLooked = { kind: "not-looked" };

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
  /** The Mac has said it since this was begun. Before that it is what was known when it was open last. */
  isSaid(): boolean;
  /** The Mac said this as the answer to something sent. */
  took(data: T): void;
  /** Asks until the Mac says how it stands; null where it refuses to say, or nobody looks any more. */
  sure(): Promise<T | null>;
}

export function createNewest<T>({ ask, last }: Repeated<T>, clock: Clock): Newest<T> {
  /** Counts the answers to what was sent. */
  let answers = 0;
  let running = false;
  let isSaid = false;

  const look = async () => {
    for (;;) {
      const before = answers;
      const answer = await ask();
      if (before === answers) return answer;
    }
  };
  const poll = createPoll({ ask: look, last }, clock);
  /** What the poll said last. Something else that stands there came as an answer, and is newer. */
  let { data: read } = poll.state();
  const state = createWatched<Read<T>>({ data: read, problem: null });
  poll.watch(() => {
    const { data, problem } = poll.state();
    const { data: stands } = state.get();
    isSaid ||= problem === null;
    // After a failure the poll still has what it read before the last answer, or lets go of what it had.
    state.set({ data: problem === null || stands === read ? data : stands, problem });
    read = data;
  });

  function took(data: T): void {
    answers += 1;
    isSaid = true;
    state.set({ data, problem: null });
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      poll.start();
      // It has told of what is remembered by now, and asks from here on.
      isSaid = false;
    },
    stop() {
      running = false;
      poll.stop();
    },
    wake: poll.wake,
    isSaid: () => isSaid,
    took,
    async sure() {
      while (running) {
        const answer = await ask();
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
