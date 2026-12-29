import type { Cancel, Clock, Sender } from "../../../sdk/use-cases";
import { type Looked, getDocuments, postDocumentsLooked } from "../entities/contract";
import type { Front } from "./ports";

/** It is new no longer in the list of what is new, and nothing else is another for it. */
const CHANGES = { changes: [getDocuments] } as const;

/** A page counts as looked at once it was in front this long. */
const SECONDS = 5;

/**
 * Tells the Mac that a page was looked at, once for each edition, so that it is
 * no longer new on any device. A page only passed by says nothing.
 */
export function createLooking(sender: Sender, clock: Clock, front: Front) {
  let stop: Cancel = () => undefined;
  let told: string | null = null;
  return {
    /** Null for what is no page to note: a draft, or none yet. */
    at(page: Looked | null): void {
      stop();
      const name = page && JSON.stringify([page.project, page.page, page.edition]);
      if (page === null || name === told) return;
      let seconds = 0;
      stop = clock.every(1000, () => {
        if (!front.is()) return;
        seconds += 1;
        if (seconds < SECONDS) return;
        stop();
        told = name;
        // Not told is no harm: the page stays new until the next look.
        void sender.send(postDocumentsLooked, page, CHANGES);
      });
    },
    leave(): void {
      stop();
    },
  };
}
