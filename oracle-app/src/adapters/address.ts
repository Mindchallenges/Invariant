import type { Address, Here } from "../use-cases/ports";
import { createWatched } from "../use-cases/watched";

/** Where the app stands: a screen's path, and the query as it was written and as it is read. */
interface Standing {
  readonly path: string;
  readonly text: string;
  readonly query: Readonly<Record<string, string>>;
}

/**
 * The address's query with the path it belongs to, as the router tells them. The
 * browser says nothing when a router moves, so whoever draws the router's state
 * hands both in here.
 */
export function createAddress(): Address & { became(path: string, query: string): void } {
  const state = createWatched<Standing | null>(null);
  return {
    query(path) {
      const standing = state.get();
      return standing?.path === path ? standing.query : null;
    },
    watch: state.watch,
    became(path, text) {
      const last = state.get();
      // The query stays the same object until it changes: who watches it draws again for a new one.
      if (last?.path === path && last.text === text) return;
      state.set({ path, text, query: Object.fromEntries(new URLSearchParams(text)) });
    },
  };
}

/** The path the browser stands at, and its query. */
export function browserPlace(): { readonly path: string; readonly query: Readonly<Record<string, string>> } {
  const { pathname, search } = window.location;
  return { path: pathname, query: Object.fromEntries(new URLSearchParams(search)) };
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
