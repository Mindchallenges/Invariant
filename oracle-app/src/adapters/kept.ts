import type { Kept } from "../use-cases/ports";

/** The store is asked for each time: a browser that has none throws when it is named. */
const keptIn = (store: () => Storage, name: string): Kept => ({
  read() {
    try {
      return store().getItem(name);
    } catch {
      return null;
    }
  },
  write(text) {
    try {
      if (text === null) store().removeItem(name);
      else store().setItem(name, text);
      return store().getItem(name) === text;
    } catch {
      return false;
    }
  },
});

/**
 * Kept in the tab's own store: it outlives a reload and goes with the tab. What
 * somebody typed is kept here and nowhere else (the user's ruling in ADR-045).
 */
export const createKept = (name: string): Kept => keptIn(() => sessionStorage, name);

/** Kept by this browser for good. Never for what somebody typed. */
export const createStored = (name: string): Kept => keptIn(() => localStorage, name);
