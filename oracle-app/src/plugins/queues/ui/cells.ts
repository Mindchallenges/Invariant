"use client";

import { type FocusEvent, type KeyboardEvent, type RefObject, useLayoutEffect, useRef, useState } from "react";

const CELL = "data-cell";

/** The buttons of a line, of which the Tab key stops at one. */
export interface Cells {
  /** What makes a button the cell with this key. */
  of(key: string): { readonly "data-cell": string; readonly tabIndex: number };
}

export interface Roving extends Cells {
  readonly onKeyDown: (event: KeyboardEvent) => void;
  readonly onFocus: (event: FocusEvent) => void;
  readonly onBlur: () => void;
}

export const cellIn = (box: Element | null, key: string): HTMLElement | null =>
  [...(box?.querySelectorAll<HTMLElement>(`[${CELL}]`) ?? [])].find((cell) => cell.getAttribute(CELL) === key) ?? null;

interface Asked {
  readonly box: RefObject<HTMLElement | null>;
  /** The cells there are, in the order of the page. */
  readonly keys: readonly string[];
  /** Where the Tab key stops first. */
  readonly first: string | null;
  /** Where a key leads from the cell at a place, or null. */
  readonly move: (at: number, key: string) => number | null;
  /** The cell that takes the place of one that is gone, by the keys before and now. */
  readonly after: (gone: string, before: readonly string[]) => string | null;
}

/**
 * One stop of the Tab key for a whole line; the arrows go on from there. A cell
 * that had the keyboard and went away, or was drawn anew elsewhere, gives it on.
 */
export function useRoving({ box, keys, first, move, after }: Asked): Roving {
  const [at, setAt] = useState<string | null>(null);
  /** The cell with the keyboard. React sends no blur for one it takes away itself. */
  const holds = useRef<string | null>(null);
  const before = useRef(keys);
  const tab = at !== null && keys.includes(at) ? at : first;

  useLayoutEffect(() => {
    const were = before.current;
    before.current = keys;
    const gone = holds.current;
    if (gone === null || were === keys) return;
    const active = document.activeElement;
    const isHere = active !== null && active === cellIn(box.current, gone);
    const next = isHere || active === document.body ? after(gone, were) : null;
    if (next !== null && !(isHere && next === gone)) cellIn(box.current, next)?.focus({ preventScroll: true });
  });

  return {
    of: (key) => ({ "data-cell": key, tabIndex: key === tab ? 0 : -1 }),
    onFocus(event) {
      const key = event.target.getAttribute(CELL);
      if (key === null) return;
      holds.current = key;
      setAt(key);
    },
    onBlur: () => void (holds.current = null),
    onKeyDown(event) {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || holds.current === null) return;
      const from = keys.indexOf(holds.current);
      const to = move(from, event.key);
      const key = to === null ? undefined : keys[to];
      if (key === undefined) return;
      event.preventDefault();
      cellIn(box.current, key)?.focus();
    },
  };
}
