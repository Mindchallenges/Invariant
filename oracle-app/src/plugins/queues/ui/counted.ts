import { useEffect } from "react";
import type { Card } from "../entities/contract";

/** How many things call, each that a fold holds too. */
export const callsIn = (cards: readonly Card[]): number =>
  cards.reduce((sum, { holds }) => sum + Math.max(1, holds.length), 0);

const plain = (title: string) => title.replace(/^\(\d+\) /, "");

/**
 * Puts what calls before the name of the browser's tab, "(3) Lines · Oracle", for as long as the
 * screen is there. The name itself is the frame's, which may write it after the screen is drawn,
 * so it is looked at each time; and another screen's own is left as it is.
 */
export function useCountedTab(calls: number): void {
  useEffect(() => {
    const named = plain(document.title);
    document.title = calls > 0 ? `(${calls}) ${named}` : named;
  });
  useEffect(
    () => () => {
      document.title = plain(document.title);
    },
    [],
  );
}
