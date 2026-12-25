"use client";

import { type RefObject, useLayoutEffect, useSyncExternalStore } from "react";

/** How much room there is: a phone folds, a Mac has the task beside its conversation. */
export type Room = "phone" | "tablet" | "mac";

/** From this many pixels on nothing folds, and two columns stand beside each other (board 23). */
const [UNFOLDED, BESIDE] = [720, 1024];

const roomNow = (): Room => {
  const width = window.innerWidth;
  if (width >= BESIDE) return "mac";
  return width >= UNFOLDED ? "tablet" : "phone";
};

const onResize = (changed: () => void) => {
  window.addEventListener("resize", changed);
  return () => window.removeEventListener("resize", changed);
};

export const useRoom = (): Room => useSyncExternalStore(onResize, roomNow, () => "phone");

/** Whether the device asks for less motion. */
export const isCalm = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Never less than this share of the window, however much stands above. */
const LEAST = 0.5;

/**
 * Gives a box the rest of the window below where it begins: all of it, so that what is
 * in it scrolls by itself, or at least that much, so that its foot stands at the end of
 * the window however little is in it.
 */
export function useRest(box: RefObject<HTMLElement | null>, gives: "height" | "minHeight", isThere: boolean): void {
  useLayoutEffect(() => {
    const element = box.current;
    if (!isThere || element === null) return undefined;
    const measure = () => {
      const above = element.getBoundingClientRect().top + window.scrollY;
      const below = Number.parseFloat(getComputedStyle(document.body).paddingBottom) || 0;
      element.style[gives] = `${Math.max(window.innerHeight - above - below, window.innerHeight * LEAST)}px`;
    };
    measure();
    window.addEventListener("resize", measure);
    // What stands above it may grow: a first line that asks for something, a warning in the header.
    const watching = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    if (element.previousElementSibling !== null) watching?.observe(element.previousElementSibling);
    const header = document.querySelector("header");
    if (header !== null) watching?.observe(header);
    return () => {
      window.removeEventListener("resize", measure);
      watching?.disconnect();
      element.style[gives] = "";
    };
  }, [box, gives, isThere]);
}
