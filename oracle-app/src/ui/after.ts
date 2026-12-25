"use client";

import { type FocusEvent, type RefObject, useEffect, useLayoutEffect, useRef } from "react";
import { useActionState } from "./host";

/** Looks again as soon as an action is over. The engine reads anew from then on. */
export function useAfterAction(then: () => void): void {
  const { step } = useActionState();
  const last = useRef(then);
  useEffect(() => {
    last.current = then;
  });
  useEffect(() => {
    if (step === "done" || step === "stopped") last.current();
  }, [step]);
}

/** After an action whose button has gone with what it did, the screen has the keyboard, and not nothing. */
export function useFocusKept(box: RefObject<HTMLElement | null>): void {
  const { step } = useActionState();
  const last = useRef(step);
  useLayoutEffect(() => {
    const isPutAway = step === "none" && last.current !== "none";
    last.current = step;
    if (isPutAway && document.activeElement === document.body) box.current?.focus({ preventScroll: true });
  }, [step, box]);
}

/**
 * For a box whose inside gives way to something else: where what had the keyboard
 * in it is gone, the box has it. Spread over the element that is the box.
 */
export function useFocusHeld() {
  const box = useRef<HTMLDivElement>(null);
  /** React sends no blur for what it takes away itself, so this stays true then. */
  const holds = useRef(false);
  useLayoutEffect(() => {
    if (holds.current && document.activeElement === document.body) box.current?.focus({ preventScroll: true });
  });
  return {
    ref: box,
    tabIndex: -1,
    onFocus: () => void (holds.current = true),
    onBlur({ target, relatedTarget }: FocusEvent) {
      holds.current = false;
      // A button that cannot be tapped any more loses the keyboard a frame later, when nothing may be drawn again.
      if (relatedTarget === null && target.matches(":disabled")) box.current?.focus({ preventScroll: true });
    },
  } as const;
}
