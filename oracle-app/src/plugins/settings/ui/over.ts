"use client";

import { useRef } from "react";
import { useHere } from "../../../sdk";

type Query = Readonly<Record<string, string>>;

/**
 * A sheet over the screen, named in its address: opening it is a step, so Back closes it.
 *
 * @param below what the address says without the sheet
 */
export function useOver(below: Query): { readonly open: (more: Query) => void; readonly close: () => void } {
  const here = useHere();
  /** Whether it was opened from here, so that closing it is going back. */
  const pushed = useRef(false);
  return {
    open(more) {
      here.push({ ...below, ...more });
      pushed.current = true;
    },
    close() {
      if (pushed.current) here.back();
      else here.replace(below);
      pushed.current = false;
    },
  };
}
