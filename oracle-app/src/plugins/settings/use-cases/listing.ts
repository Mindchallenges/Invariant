import { type Settings, getSettings } from "../entities/contract";
import { type Clock, type Poll, type Reader, createPoll } from "../../../sdk/use-cases";

/** The settings of the project that is looked at, read again and again. */
export interface Listing extends Poll<Settings> {
  /** Another project's from now on; null for the first there is. */
  show(project: string | null): void;
}

export function createListing(reader: Reader, clock: Clock, first: string | null): Listing {
  let wanted = first;
  const poll = createPoll(async () => {
    for (;;) {
      const asked = wanted;
      const answer = await reader.read(getSettings, asked === null ? {} : { query: { project: asked } });
      // An answer about the project before this one would show the wrong values.
      if (asked === wanted) return answer;
    }
  }, clock);
  return {
    ...poll,
    show(project) {
      if (project === wanted) return;
      wanted = project;
      void poll.wake();
    },
  };
}
