import type { Mine } from "../entities/mine";

/** Takes one sending from the screen that made it to the conversation's, in the page's memory and once. */
export interface Handing {
  give(mine: Mine): void;
  /** The one that is for this conversation, or null. Whichever there was, it is not there a second time. */
  take(of: string): Mine | null;
  /** Lets go of one that nobody took. */
  drop(): void;
}

export function createHanding(): Handing {
  let held: Mine | null = null;
  return {
    give: (mine) => void (held = mine),
    take(of) {
      const mine = held?.sent.of === of ? held : null;
      held = null;
      return mine;
    },
    drop: () => void (held = null),
  };
}
