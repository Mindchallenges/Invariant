"use client";

import { useSyncExternalStore } from "react";

const onResize = (changed: () => void) => {
  window.addEventListener("resize", changed);
  return () => window.removeEventListener("resize", changed);
};

// The style sheet knows where a Mac's layout begins; its width is said there and nowhere else.
const isMac = () => getComputedStyle(document.documentElement).getPropertyValue("--sheet-height").trim() === "100%";

/**
 * Whether a list and what was tapped in it stand beside each other, as on a Mac.
 * @param from the least width in pixels, where more than two columns are to
 */
export const useRoomBeside = (from = 0): boolean =>
  useSyncExternalStore(onResize, () => isMac() && window.innerWidth >= from, () => false);
