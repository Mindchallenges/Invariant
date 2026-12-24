"use client";

import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import { type Answer, createStored, useHost, useQuery } from "../../../sdk";
import { browserFront, browserSteps } from "../adapters/browser";
import { type Where, whereOf } from "../entities/where";
import { type Asking, type AskingState, createAsking } from "../use-cases/asking";
import { createSpots } from "../use-cases/spots";

/** What the plug-in's screens are lent of the browser, put together once. */
export const LENT = {
  steps: browserSteps,
  front: browserFront,
  spots: createSpots(createStored("oracle.library.read")),
} as const;

/** The document the address names; undefined until the page runs in a browser, null for none. */
export function useWhere(): Where | null | undefined {
  const query = useQuery();
  return useMemo(() => (query === null ? undefined : whereOf(query)), [query]);
}

/** One question at a time to the Mac, for as long as the screen is there. */
export function useAsking<Q, T>(read: (question: Q) => Promise<Answer<T>>): [AskingState<Q, T>, Asking<Q, T>["ask"]] {
  const { clock } = useHost();
  const [asking] = useState(() => createAsking(read, clock));
  useEffect(() => asking.stop, [asking]);
  return [useSyncExternalStore(asking.watch, asking.state, asking.state), asking.ask];
}

const onResize = (changed: () => void) => {
  window.addEventListener("resize", changed);
  return () => window.removeEventListener("resize", changed);
};
// The style sheet knows where a Mac's layout begins; its width is said there and nowhere else.
const isMac = () => getComputedStyle(document.documentElement).getPropertyValue("--sheet-height").trim() === "100%";

/** Whether there is room beside the page. */
export function useRoom(): boolean {
  return useSyncExternalStore(onResize, isMac, () => false);
}
