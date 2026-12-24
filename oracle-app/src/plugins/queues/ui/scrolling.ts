"use client";

import { type RefObject, type UIEvent, useCallback, useEffect, useLayoutEffect, useRef } from "react";
import { type Side, isAt, nearEnds, nearestOf, opensAt } from "../entities/geometry";
import type { Held } from "../use-cases/lines";

const ITEM = "data-item";

/** What makes an element one a reader can be held at. */
export const item = (key: string) => ({ [ITEM]: key });

const itemsIn = (box: Element): HTMLElement[] => [...box.querySelectorAll<HTMLElement>(`[${ITEM}]`)];
const keyOf = (one: Element): string => one.getAttribute(ITEM) ?? "";

/** Whether the device asks for less motion. */
const isCalm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

interface AskedOfLine {
  readonly box: RefObject<HTMLElement | null>;
  readonly project: string;
  /** Where the reader left each line; one that is at now is not in it. */
  readonly held: Map<string, Held>;
  /** How many items stand before now. */
  readonly ahead: number;
  /** What is drawn, another one with each change. */
  readonly drawn: unknown;
  readonly onNear: (side: Side) => void;
}

/**
 * A line that opens at now and stays there until its reader scrolls. From then on
 * the stop at its left edge stays where it is, whatever comes in before it.
 */
export function useLineScroll({ box, project, held, ahead, drawn, onNear }: AskedOfLine) {
  /** The keys that were drawn last, to find the nearest of one that is gone. */
  const order = useRef<readonly string[]>([]);
  /** Where this module put the line. The browser tells of that as of any scroll. */
  const put = useRef(-1);
  /** On its way to now, which a new answer must not cut short halfway. */
  const going = useRef(false);

  const now = useCallback(
    (line: HTMLElement) => {
      const spacing = line.querySelector<HTMLElement>("[data-plain]")?.offsetWidth ?? line.clientWidth;
      return { opens: opensAt(ahead, spacing, line.clientWidth), spacing };
    },
    [ahead],
  );

  const place = useCallback(() => {
    const line = box.current;
    if (line === null) return;
    const items = itemsIn(line);
    const were = order.current;
    order.current = items.map(keyOf);
    const at = held.get(project);
    const key = at === undefined ? null : nearestOf(were.length > 0 ? were : order.current, at.key, new Set(order.current));
    const stop = key === null ? undefined : items.find((one) => keyOf(one) === key);
    if (at === undefined || stop === undefined) {
      held.delete(project);
      line.scrollLeft = now(line).opens;
    } else {
      held.set(project, { key: keyOf(stop), into: at.into });
      line.scrollLeft = stop.offsetLeft + at.into;
    }
    going.current = false;
    put.current = line.scrollLeft;
  }, [box, project, held, now]);

  useLayoutEffect(place, [place, drawn]);
  useEffect(() => {
    window.addEventListener("resize", place);
    return () => window.removeEventListener("resize", place);
  }, [place]);

  return {
    onScroll({ currentTarget: line }: UIEvent<HTMLElement>) {
      const offset = line.scrollLeft;
      if (Math.abs(offset - put.current) < 1) return;
      put.current = -1;
      const { opens, spacing } = now(line);
      if (isAt(offset, opens, line.scrollWidth - line.clientWidth)) {
        going.current = false;
        held.delete(project);
        return;
      }
      if (going.current) return;
      const seen = itemsIn(line).find((one) => one.offsetLeft + one.offsetWidth > offset);
      if (seen !== undefined) held.set(project, { key: keyOf(seen), into: offset - seen.offsetLeft });
      for (const side of nearEnds({ offset, width: line.clientWidth, whole: line.scrollWidth, spacing })) onNear(side);
    },
    /** A finger or a wheel takes the line over. */
    onTaken: () => void (going.current = false),
    toNow() {
      const line = box.current;
      if (line === null) return;
      held.delete(project);
      going.current = true;
      line.scrollTo({ left: now(line).opens, behavior: isCalm() ? "auto" : "smooth" });
    },
  };
}

/** An element, and where on the window its top was. */
interface Stood {
  readonly one: HTMLElement;
  readonly top: number;
}

/**
 * Keeps what is read where it is while the page above it changes: the first items
 * on the window stay there. At the very top nothing is held, so that a new call is
 * seen, unless `grown` says that the reader asked for what came in.
 */
export function useHeldPage(box: RefObject<HTMLElement | null>, grown: unknown): void {
  const stood = useRef<readonly Stood[]>([]);
  const at = useRef(0);
  const last = useRef(grown);

  const look = useCallback(() => {
    at.current = window.scrollY;
    const all = box.current === null ? [] : itemsOfPage(box.current);
    stood.current = all.map((one) => ({ one, top: one.getBoundingClientRect().top })).filter(({ top }) => top >= 0 && top < window.innerHeight);
  }, [box]);

  // After each drawing: whoever changes the page draws this screen again.
  useLayoutEffect(() => {
    const isAsked = last.current !== grown;
    last.current = grown;
    const kept = stood.current.find(({ one }) => one.isConnected);
    if (kept !== undefined && (at.current > 0 || isAsked)) {
      const moved = kept.one.getBoundingClientRect().top - (kept.top + at.current - window.scrollY);
      if (Math.abs(moved) >= 1) window.scrollBy({ top: moved, behavior: "instant" });
    }
    look();
  });
  useEffect(() => {
    window.addEventListener("scroll", look, { passive: true });
    window.addEventListener("resize", look);
    return () => {
      window.removeEventListener("scroll", look);
      window.removeEventListener("resize", look);
    };
  }, [look]);
}

const BLOCK = "data-block";

/** What makes an element one the page is held at. */
export const block = { [BLOCK]: "" };

const itemsOfPage = (box: Element): HTMLElement[] => [...box.querySelectorAll<HTMLElement>(`[${BLOCK}]`)];
