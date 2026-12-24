"use client";

import type { ReactNode } from "react";
import { Close } from "./Close";
import { useDialog } from "./dialog";
import styles from "./FullScreen.module.css";

interface FullScreenProps {
  /** What it is, for who cannot see it. */
  readonly name: string;
  readonly onClose: () => void;
  /** What can be done with it, beside its cross. */
  readonly tools?: ReactNode;
  readonly children: ReactNode;
}

/** Over the whole screen: a picture or a drawing, to be looked at closely. */
export function FullScreen({ name, onClose, tools, children }: FullScreenProps) {
  const dialog = useDialog();
  return (
    <dialog ref={dialog} className={styles.whole} aria-label={name} onCancel={onClose}>
      <div className={styles.head}>
        <Close onClose={onClose} />
        {tools !== undefined && <div className={styles.tools}>{tools}</div>}
      </div>
      {children}
    </dialog>
  );
}
