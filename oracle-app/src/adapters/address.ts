import type { Address, Here } from "../use-cases/ports";
import { createWatched } from "../use-cases/watched";

/**
 * The address's query, as the router tells it. The browser says nothing when a
 * router moves, so whoever draws the router's state hands it in here.
 */
export function createAddress(): Address & { became(query: string): void } {
  const state = createWatched<Readonly<Record<string, string>> | null>(null);
  let last: string | null = null;
  return {
    query: state.get,
    watch: state.watch,
    became(query) {
      if (query === last) return;
      last = query;
      state.set(Object.fromEntries(new URLSearchParams(query)));
    },
  };
}

/** The path the browser stands at below `base`, and its query. */
export function placeUnder(base: string): { readonly path: string; readonly query: Readonly<Record<string, string>> } {
  const { pathname, search } = window.location;
  return {
    path: pathname.startsWith(base) ? pathname.slice(base.length) : pathname,
    query: Object.fromEntries(new URLSearchParams(search)),
  };
}

const textOf = (query: Readonly<Record<string, string>>) => `?${new URLSearchParams(query).toString()}`;

/** The browser's own history. The router hears of a step from the browser, and loads nothing. */
export const browserHere: Here = {
  push: (query) => window.history.pushState(null, "", textOf(query)),
  replace(query) {
    try {
      window.history.replaceState(null, "", textOf(query));
    } catch {
      // Safari takes a hundred in half a minute and throws at the next. The
      // address is then a little behind, and right again with the next one.
    }
  },
  back: () => window.history.back(),
};
