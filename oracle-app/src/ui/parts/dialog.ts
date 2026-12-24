"use client";

import { type RefObject, useLayoutEffect, useRef } from "react";

/** Opens the dialog it is given to over the page, for as long as it is drawn. */
export function useDialog(): RefObject<HTMLDialogElement | null> {
  const dialog = useRef<HTMLDialogElement>(null);
  // Before the element leaves the page, not after: only a dialog that is still
  // there gives the focus back when it closes.
  useLayoutEffect(() => {
    const shown = dialog.current;
    shown?.showModal();
    return () => shown?.close();
  }, []);
  return dialog;
}
