import type { Busy } from "./busy";
import type { Page } from "./ports";

/**
 * Loads the page again when the Mac serves another build than this one: once
 * for each, and only when nothing is being typed or signed (ADR-045 D2).
 *
 * Every answer says which build it is from, so what is put off now is simply
 * looked at again with the next one.
 */
export interface Renewal {
  /** An answer came from this build. */
  saw(build: string): void;
  /** The page moved to its HTTPS name; loading it again leads there. */
  moved(): void;
}

export function createRenewal(own: string, page: Page, busy: Busy): Renewal {
  function loadAgainFor(what: string): void {
    // Once: a page still on the old build after this would load for ever.
    if (page.loadedFor() === what) return;
    if (busy.held() || page.typing()) return;
    // A browser that remembers nothing could not tell the second time.
    if (page.rememberLoadedFor(what)) page.loadAgain();
  }
  return {
    saw(build) {
      // Empty: the Mac has no app to serve, so loading again would lose this one.
      if (build !== "" && build !== own) loadAgainFor(build);
    },
    moved: () => loadAgainFor("https"),
  };
}
