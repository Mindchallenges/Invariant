"use client";

import { type ReactNode, useId } from "react";
import { Close } from "./Close";
import { useDialog } from "./dialog";
import styles from "./Sheet.module.css";

interface SheetProps {
  /** The small line above the title: whose it is, or what stands still meanwhile. */
  readonly over?: ReactNode;
  readonly title: string;
  readonly onClose: () => void;
  readonly children: ReactNode;
}

/**
 * A sheet over the page: from the bottom on a phone, a panel at the right on a
 * Mac. Its head stays while the rest scrolls. The browser's own dialog keeps the
 * keyboard inside it, closes it on Escape and gives the focus back.
 */
export function Sheet({ over, title, onClose, children }: SheetProps) {
  const dialog = useDialog();
  const heading = useId();
  return (
    <dialog ref={dialog} className={styles.sheet} aria-labelledby={heading} onCancel={onClose}>
      <div className={styles.head}>
        <div className={styles.names}>
          {over !== undefined && <p className={styles.over}>{over}</p>}
          <h2 id={heading} className={styles.title}>
            {title}
          </h2>
        </div>
        <Close onClose={onClose} />
      </div>
      <div className={styles.inside}>{children}</div>
    </dialog>
  );
}
