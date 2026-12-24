"use client";

import { type RefObject, useCallback, useEffect, useLayoutEffect, useRef } from "react";
import type { Spot } from "../entities/parts";
import type { Aim } from "../use-cases/reading";

/** Milliseconds without a scroll after which the reader is at rest. */
const REST = 250;
/** How far under the top edge it is looked for what is read: a gap may be there. */
const DEPTHS = [4, 24, 60, 120];

/** The element at the top of the screen, if it is one of the text's. */
function atTop(text: HTMLElement): Element | null {
  const { left, width } = text.getBoundingClientRect();
  for (const depth of DEPTHS) {
    const found = document.elementFromPoint(left + width / 2, depth);
    if (found !== null && text.contains(found) && found.closest("[data-block]") !== null) return found;
  }
  return null;
}

/** What stands after an element in the text, and not in it. */
function after(text: HTMLElement, element: Element): Element | null {
  for (let at: Element | null = element; at !== null && at !== text; at = at.parentElement) {
    if (at.nextElementSibling !== null) return at.nextElementSibling;
  }
  return null;
}

/**
 * What must not move while the page changes: the first thing that begins on the
 * screen. Not what the screen's edge cuts: a drawing may find its size there, and
 * then what is under it would go down.
 */
function anchorIn(text: HTMLElement): Element | null {
  const top = atTop(text);
  for (let at = top; at !== null; ) {
    const box = at.getBoundingClientRect();
    if (box.top >= 0 && box.width > 0) return at;
    at = (box.bottom > 0 ? at.firstElementChild : null) ?? after(text, at);
  }
  return top;
}

/** What is read, where on the screen it began, how far the page was scrolled then and how long it was. */
interface Held {
  readonly element: Element;
  readonly top: number;
  readonly y: number;
  readonly whole: number;
}

const heldAt = (element: Element, top: number): Held => ({
  element,
  top,
  y: window.scrollY,
  whole: document.documentElement.scrollHeight,
});

/** How far the reader has scrolled since. Where the page got shorter, a browser goes back to its end by itself. */
function readSince({ y, whole }: Held): number {
  const { scrollHeight, clientHeight } = document.documentElement;
  const isCut = scrollHeight < whole && window.scrollY >= scrollHeight - clientHeight - 1;
  return isCut ? 0 : window.scrollY - y;
}

/** An element by a name the page gave it. */
export function placeIn(text: HTMLElement, place: string): HTMLElement | null {
  return text.querySelector<HTMLElement>(`[data-places~="${CSS.escape(place)}"]`);
}

const blockOf = (text: HTMLElement, { part, block }: Spot) =>
  text.querySelector<HTMLElement>(`[data-block="${part}.${block}"]`);

interface Reader {
  readonly text: RefObject<HTMLElement | null>;
  /** Where the focus goes when the page is opened at its top. */
  readonly title: RefObject<HTMLElement | null>;
  readonly aim: Aim | null;
  /** Whatever this is, another one means that the text changed. */
  readonly parts: unknown;
  readonly onRest: (at: { readonly part: number; readonly block: number; readonly offset: number } | null) => void;
}

/**
 * Keeps what is read where it is (ADR-045 I21). Parts come and go above it and
 * drawings find their size there, and not every browser holds a page still by
 * itself; so this does it in all of them, and the browser is told to leave it.
 *
 * It also goes where it is told, takes the focus there, and says where the
 * reader came to rest.
 */
export function usePlaces({ text, title, aim, parts, onRest }: Reader): void {
  const held = useRef<Held | null>(null);
  const gone = useRef(0);

  const hold = useCallback(() => {
    const element = text.current && anchorIn(text.current);
    held.current = element && heldAt(element, element.getBoundingClientRect().top);
  }, [text]);

  /** Puts right what moved by itself, and not what the reader scrolled by. */
  const settle = useCallback((read = 0) => {
    if (held.current === null || !held.current.element.isConnected) return;
    const { element } = held.current;
    const top = held.current.top - read;
    const by = element.getBoundingClientRect().top - top;
    if (Math.abs(by) < 1) return;
    window.scrollBy(0, by);
    held.current = heldAt(element, top);
  }, []);

  useLayoutEffect(() => {
    if (text.current === null || aim === null || aim.number === gone.current) return settle();
    const isFirst = gone.current === 0;
    gone.current = aim.number;
    const { spot, place } = aim;
    const block = spot && blockOf(text.current, spot);
    const target = block ?? (place === null ? null : placeIn(text.current, place));
    if (target === null) window.scrollTo(0, 0);
    else if (block !== null && spot !== null) window.scrollBy(0, block.getBoundingClientRect().top + spot.offset);
    else target.scrollIntoView({ block: "start" });
    // Coming back is no move: whoever left the focus somewhere finds the page as it was.
    focusOn(block === null ? (target ?? title.current) : null, isFirst);
    hold();
  }, [text, title, aim, parts, settle, hold]);

  useEffect(() => {
    const element = text.current;
    if (element === null) return undefined;
    let rest: ReturnType<typeof setTimeout> | undefined;
    const rested = () => {
      rest = undefined;
      onRest(restOf(element));
    };
    const scrolled = () => {
      // A drawing may have found its size above in the same frame, and a browser tells
      // of the scroll first: what that moved is put right before another place is held.
      settle(held.current === null ? 0 : readSince(held.current));
      hold();
      clearTimeout(rest);
      rest = setTimeout(rested, REST);
    };
    // A tap may lead away before the rest is over: where they were is noted first.
    const tapped = () => {
      if (rest === undefined) return;
      clearTimeout(rest);
      rested();
    };
    const grown = new ResizeObserver(() => settle());
    grown.observe(element);
    window.addEventListener("scroll", scrolled, { passive: true });
    window.addEventListener("click", tapped, true);
    return () => {
      clearTimeout(rest);
      grown.disconnect();
      window.removeEventListener("scroll", scrolled);
      window.removeEventListener("click", tapped, true);
    };
  }, [text, hold, settle, onRest]);
}

/** The block at the top of the screen and how much of it is above; null at the page's head. */
function restOf(text: HTMLElement) {
  const block = atTop(text)?.closest<HTMLElement>("[data-block]");
  const [part, number] = (block?.dataset["block"] ?? "").split(".").map(Number);
  if (block === null || block === undefined || part === undefined || number === undefined) return null;
  return { part, block: number, offset: Math.round(-block.getBoundingClientRect().top) };
}

function focusOn(target: HTMLElement | null, isFirst: boolean): void {
  if (target === null) return;
  // Somebody already typing in a page that just opened keeps the keyboard.
  if (isFirst && document.activeElement instanceof HTMLInputElement) return;
  if (target.tabIndex < 0) target.setAttribute("tabindex", "-1");
  target.focus({ preventScroll: true });
}
