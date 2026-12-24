"use client";

import { type ReactNode, createContext, useContext } from "react";
import { ScreenLink } from "../../../sdk";
import { type Where, isSameText, queryOf } from "../entities/where";
import { LENT } from "./library";

/** What a document's own screen lends to what is drawn in it. */
export interface Open {
  readonly where: Where;
  /** Shows another place or another document, without loading the screen again. */
  readonly go: (to: Where) => void;
}

const Opened = createContext<Open | null>(null);
export const OpenProvider = Opened.Provider;

/** The document that is open; null outside its screen. */
export const useOpen = (): Open | null => useContext(Opened);

interface ToProps {
  readonly to: Where;
  readonly className?: string | undefined;
  readonly current?: boolean;
  readonly onGo?: () => void;
  readonly children: ReactNode;
}

/** A link to a document. Inside a document's screen a plain tap moves in place. */
export function To({ to, className, current = false, onGo, children }: ToProps) {
  const open = useOpen();
  return (
    <ScreenLink
      screen="page"
      query={queryOf(to)}
      className={className}
      current={current}
      onTap={(event) => {
        // Asked for by name, so it opens there and not where it was left.
        if (to.place !== null) LENT.spots.keep(to, null);
        onGo?.();
        if (open === null) return;
        event.preventDefault();
        open.go(to);
      }}
    >
      {children}
    </ScreenLink>
  );
}

/** Whether a link leads to the text that is open. */
export const isOpen = (open: Open | null, to: Where): boolean => open !== null && isSameText(open.where, to);
