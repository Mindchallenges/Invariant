"use client";

import { type RefObject, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { isCalm } from "./room";

const TURN = "data-turn";

/** What makes an element one that is kept where it is while the page around it changes. */
export const turnPlace = (key: string) => ({ [TURN]: key });

/** Within this many pixels of the end the reader reads along. */
const NEAR_END = 48;

/** What scrolls: the page itself, or a box of its own on a Mac. */
interface Scroller {
  readonly target: Window | HTMLElement;
  at(): number;
  room(): number;
  whole(): number;
  to(top: number, isSmooth: boolean): void;
}

const ofPage: Scroller = {
  target: globalThis.window,
  at: () => window.scrollY,
  room: () => window.innerHeight,
  whole: () => document.documentElement.scrollHeight,
  to: (top, isSmooth) => window.scrollTo({ top, behavior: isSmooth ? "smooth" : "instant" }),
};

const ofBox = (box: HTMLElement): Scroller => ({
  target: box,
  at: () => box.scrollTop,
  room: () => box.clientHeight,
  whole: () => box.scrollHeight,
  to: (top, isSmooth) => box.scrollTo({ top, behavior: isSmooth ? "smooth" : "instant" }),
});

interface Reading {
  /** The box around all of it. */
  readonly box: RefObject<HTMLElement | null>;
  /** The box scrolls by itself. */
  readonly isOwn: boolean;
  /** The last turn there is; null while nothing is read. */
  readonly last: string | null;
  /** How many were sent from here. One's own is always shown. */
  readonly sent: number;
  /** How far the page still goes below its end: the room of what is folded there. */
  readonly spare: () => number;
  /** The reader scrolled, this many pixels from where they last stood still. */
  readonly onRead: (by: number) => void;
  readonly onTop: () => void;
}

/**
 * Keeps a conversation where its reader is: at its end while they are there, else at the
 * turn they read, whatever comes in above or below.
 */
export function useReading({ box, isOwn, last, sent, spare, onRead, onTop }: Reading) {
  const isThere = last !== null;
  const [hasNew, setNew] = useState(false);
  const isAtEnd = useRef(true);
  /** The turns in view, and where each stood. */
  const stood = useRef<readonly { readonly one: Element; readonly top: number }[]>([]);
  /** Where the reader stood still, and where this module put the page. The browser tells of both alike. */
  const [still, put] = [useRef(0), useRef(-1)];
  const [lastWas, sentWas, wholeWas] = [useRef<string | null>(null), useRef(sent), useRef(0)];

  const scroller = useCallback(() => (isOwn && box.current !== null ? ofBox(box.current) : ofPage), [box, isOwn]);

  /** Where the last turn stands right above what is at the foot. */
  const endOf = useCallback((page: Scroller) => Math.max(0, page.whole() - page.room() - spare()), [spare]);

  const look = useCallback(() => {
    const page = scroller();
    isAtEnd.current = page.at() >= endOf(page) - NEAR_END;
    wholeWas.current = page.whole();
    const turns = [...(box.current?.querySelectorAll(`[${TURN}]`) ?? [])];
    stood.current = turns.map((one) => ({ one, top: one.getBoundingClientRect().top })).filter(({ top }) => top >= 0 && top < window.innerHeight);
  }, [box, scroller, endOf, wholeWas]);

  const go = useCallback(
    (top: number, isSmooth = false) => {
      const page = scroller();
      page.to(Math.max(0, top), isSmooth);
      if (!isSmooth) put.current = page.at();
      still.current = page.at();
    },
    [scroller, put, still],
  );

  const toEnd = useCallback(
    (isSmooth = false) => {
      go(endOf(scroller()), isSmooth);
      isAtEnd.current = true;
      setNew(false);
    },
    [go, scroller, endOf],
  );

  // After each drawing: whoever changes what is above or below draws this screen again.
  useLayoutEffect(() => {
    if (last === null) {
      lastWas.current = null;
      // What was let go is not held by its elements either.
      stood.current = [];
      return;
    }
    const whole = scroller().whole();
    const isFirst = lastWas.current === null;
    const isMore = lastWas.current !== last;
    const isMine = sent > sentWas.current;
    const isGrown = isMore || whole !== wholeWas.current;
    [lastWas.current, sentWas.current] = [last, sent];
    if (isFirst || isMine || (isGrown && isAtEnd.current)) toEnd();
    else if (isGrown) {
      const kept = stood.current.find(({ one }) => one.isConnected);
      const moved = kept === undefined ? 0 : kept.one.getBoundingClientRect().top - kept.top;
      if (Math.abs(moved) >= 1) go(scroller().at() + moved);
      if (isMore) setNew(true);
    }
    look();
  });

  useEffect(() => {
    if (!isThere) return undefined;
    const page = scroller();
    const scrolled = () => {
      const at = page.at();
      const isOurs = Math.abs(at - put.current) < 1;
      put.current = -1;
      look();
      if (isOurs) return;
      if (isAtEnd.current) setNew(false);
      if (at < page.room()) onTop();
      onRead(Math.abs(at - still.current));
    };
    page.target.addEventListener("scroll", scrolled, { passive: true });
    return () => page.target.removeEventListener("scroll", scrolled);
  }, [scroller, isThere, look, onRead, onTop, put, still]);

  useEffect(() => {
    const around = box.current;
    const resized = () => {
      if (isAtEnd.current && lastWas.current !== null) toEnd();
      look();
    };
    window.addEventListener("resize", resized);
    // A box of its own gets smaller too where what stands above it grows.
    const watching = isOwn && around !== null && typeof ResizeObserver !== "undefined" ? new ResizeObserver(resized) : null;
    if (around !== null) watching?.observe(around);
    // Steps that are opened stay where they are: what is below them is further down now.
    around?.addEventListener("toggle", look, true);
    return () => {
      window.removeEventListener("resize", resized);
      watching?.disconnect();
      around?.removeEventListener("toggle", look, true);
    };
  }, [box, isOwn, isThere, look, toEnd, lastWas]);

  return {
    hasNew,
    toEnd: () => toEnd(!isCalm()),
    /** What is open changed: from here on it is counted anew. */
    settle: useCallback(() => void (still.current = scroller().at()), [scroller, still]),
  };
}
