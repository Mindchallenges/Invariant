import { type Settings, getSettings } from "../entities/contract";
import { type Answer, type Clock, type Poll, type PollState, type Reader, createPoll, createWatched } from "../../../sdk/use-cases";

/** One project's list of something, read again and again. */
export interface Listing<T = Settings> extends Poll<T> {
  /** Another project's from now on; null for the first there is. */
  show(project: string | null): void;
}

/** What is read of a project, whatever it is. */
export function createListingOf<T>(read: (project: string | null) => Promise<Answer<T>>, clock: Clock, first: string | null): Listing<T> {
  let wanted = first;
  const poll = createPoll(async () => {
    for (;;) {
      const asked = wanted;
      const answer = await read(asked);
      // An answer about the project before this one would show the wrong values.
      if (asked === wanted) return answer;
    }
  }, clock);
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
      void poll.wake();
    },
  };
}

/** The settings of the project that is looked at. */
export const createListing = (reader: Reader, clock: Clock, first: string | null): Listing =>
  createListingOf((project) => reader.read(getSettings, project === null ? {} : { query: { project } }), clock, first);
