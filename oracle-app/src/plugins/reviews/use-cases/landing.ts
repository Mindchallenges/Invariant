import { type Landing, getLanding } from "../entities/contract";
import { type Disagreeing, NOTHING_SAID, saying, withoutSent } from "../entities/disagreeing";
import type { PollState } from "../../../sdk/entities";
import { type Clock, type KeepingReader, type Poll, createPoll, createWatched } from "../../../sdk/use-cases";

export interface LandingState extends PollState<Landing> {
  /** What is typed about which finding. It is kept here alone, so it is gone with the page. */
  readonly said: Disagreeing;
}

/** One landing as the Mac has it, and why the user disagrees with what was found. */
export interface LandingRead extends Omit<Poll<Landing>, "state"> {
  state(): LandingState;
  say(rule: string, words: string): void;
  /** Reads what is so after something was done. A read that was under way began before that. */
  again(): Promise<void>;
}

export function createLanding(reader: KeepingReader, clock: Clock, id: string): LandingRead {
  let isReading = false;
  const { ask, last } = reader.again(getLanding, { query: { id } });
  const reads = async () => {
    isReading = true;
    const answer = await ask();
    isReading = false;
    return answer;
  };
  const poll = createPoll({ ask: reads, last }, clock);
  const state = createWatched<LandingState>({ ...poll.state(), said: NOTHING_SAID });
  poll.watch(() => {
    const now = poll.state();
    const { said } = state.get();
    state.set({ ...now, said: now.data === null ? said : withoutSent(said, now.data) });
  });
  return {
    start: poll.start,
    stop: poll.stop,
    wake: poll.wake,
    watch: state.watch,
    state: state.get,
    say: (rule, words) => state.set({ ...state.get(), said: saying(state.get().said, rule, words) }),
    async again() {
      if (isReading) await poll.wake();
      await poll.wake();
    },
  };
}
