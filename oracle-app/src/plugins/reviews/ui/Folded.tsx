"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import styles from "./Inspections.module.css";

interface FoldedProps {
  readonly rows: readonly { readonly key: string; readonly row: ReactNode }[];
  /** How many stand before the rest is asked for. */
  readonly shown: number;
  /** What opens the rest, as the Mac counts it; null where there is none. */
  readonly more: string | null;
}

/** Rows with the first in view. The rest opens in place, and the keyboard goes on with the first of it. */
export function Folded({ rows, shown, more }: FoldedProps) {
  const [isOpen, setOpen] = useState(false);
  const next = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (isOpen) next.current?.focus();
  }, [isOpen]);
  const isFolded = !isOpen && more !== null;
  return (
    <ul className={styles.rows}>
      {(isFolded ? rows.slice(0, shown) : rows).map(({ key, row }, at) => (
        <li key={key} className={styles.row} {...(at === shown && isOpen ? { ref: next, tabIndex: -1 } : {})}>
          {row}
        </li>
      ))}
      {isFolded && (
        <li className={styles.row}>
          <button type="button" className={styles.more} onClick={() => setOpen(true)}>
            {more}
          </button>
        </li>
      )}
    </ul>
  );
}
