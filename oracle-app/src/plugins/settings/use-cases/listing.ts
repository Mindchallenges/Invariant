import { type Settings, getSettings } from "../entities/contract";
import { type Clock, type Poll, type PollState, type KeepingReader, type Repeated, createPoll, createWatched } from "../../../sdk/use-cases";

/** One project's list of something, read again and again. */
export interface Listing<T = Settings> extends Poll<T> {
  /** Another project's from now on; null for the first there is. */
  show(project: string | null): void;
}

/** What is read of a project, whatever it is. */
export function createListingOf<T>(of: (project: string | null) => Repeated<T>, clock: Clock, first: string | null): Listing<T> {
  let wanted = first;
  const ask = async () => {
    for (;;) {
      const asked = wanted;
      const answer = await of(asked).ask();
      // An answer about the project before this one would show the wrong values.
      if (asked === wanted) return answer;
    }
  };
  const poll = createPoll({ ask, last: () => of(wanted).last() }, clock);
  const state = createWatched<PollState<T>>(poll.state());
  poll.watch(() => state.set(poll.state()));
  return {
    ...poll,
    state: state.get,
    watch: state.watch,
    show(project) {
      if (project === wanted) return;
      wanted = project;
      // Why the one before could not be read says nothing of this one.
      state.set({ ...state.get(), problem: null });
      poll.recall();
      void poll.wake();
    },
  };
}

/** The settings of the project that is looked at. */
export const createListing = (reader: KeepingReader, clock: Clock, first: string | null): Listing =>
  createListingOf((project) => reader.again(getSettings, project === null ? {} : { query: { project } }), clock, first);
