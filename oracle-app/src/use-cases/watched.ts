import type { Cancel } from "./ports";

/** A value that tells whoever watches it when it changed: the Observer's subject
 * (docs/guidelines/patterns, gof.observer), once for every use case. */
export interface Watched<T> {
  get(): T;
  set(next: T): void;
  watch(changed: () => void): Cancel;
}

export function createWatched<T>(first: T): Watched<T> {
  const watchers = new Set<() => void>();
  let value = first;
  return {
    get: () => value,
    set(next) {
      value = next;
      for (const changed of [...watchers]) changed();
    },
    watch(changed) {
      watchers.add(changed);
      return () => void watchers.delete(changed);
    },
  };
}
