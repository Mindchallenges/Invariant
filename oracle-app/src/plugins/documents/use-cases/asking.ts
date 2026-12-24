import { type Answer, type Cancel, type Clock, type Problem, createWatched } from "../../../sdk/use-cases";

/** One question at a time, and what came of the last. */
export interface AskingState<Q, T> {
  /** What is asked now; null for nothing. */
  readonly asked: Q | null;
  /** The last answer. It stays while the next is on its way, so nothing flickers. */
  readonly data: T | null;
  /** What `data` answers. */
  readonly answers: Q | null;
  readonly problem: Problem | null;
}

export interface Asking<Q, T> {
  state(): AskingState<Q, T>;
  watch(changed: () => void): Cancel;
  /** Null asks nothing and forgets the answer. `wait` lets a fast typist go on. */
  ask(question: Q | null, wait?: number): void;
  stop(): void;
}

const PAUSES = [2000, 5000, 15_000, 60_000];

/** Whether asking again may help: a refusal stays one, a Mac that slept wakes up. */
const mayPass = (problem: Problem) => problem.kind === "unreached" || (problem.kind === "refused" && problem.status === 503);

/**
 * Asks, and shows the answer to the last question only: an earlier one that
 * comes late is dropped. It asks again by itself where no answer came.
 */
export function createAsking<Q, T>(read: (question: Q) => Promise<Answer<T>>, clock: Clock): Asking<Q, T> {
  const nothing: AskingState<Q, T> = { asked: null, data: null, answers: null, problem: null };
  const state = createWatched(nothing);
  let turn = 0;
  let next: Cancel | null = null;

  async function look(question: Q, failures: number): Promise<void> {
    const mine = turn;
    const answer = await read(question);
    if (mine !== turn) return;
    if (answer.ok) {
      state.set({ asked: question, data: answer.data, answers: question, problem: null });
      return;
    }
    state.set({ ...state.get(), problem: answer.problem });
    if (!mayPass(answer.problem)) return;
    const pause = PAUSES[Math.min(failures, PAUSES.length - 1)] ?? 0;
    next = clock.after(pause, () => void look(question, failures + 1));
  }

  const stop = () => {
    turn += 1;
    next?.();
    next = null;
  };
  return {
    state: state.get,
    watch: state.watch,
    ask(question, wait = 0) {
      stop();
      state.set(question === null ? nothing : { ...state.get(), asked: question, problem: null });
      if (question === null) return;
      if (wait === 0) void look(question, 0);
      else next = clock.after(wait, () => void look(question, 0));
    },
    stop,
  };
}
