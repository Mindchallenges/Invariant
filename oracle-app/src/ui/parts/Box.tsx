import type { ReactNode } from "react";
import styles from "./Box.module.css";
import { Tick } from "./Tick";

interface BoxProps {
  readonly on: boolean;
  readonly onChange: (on: boolean) => void;
  /** A word at its right: "now". */
  readonly mark?: ReactNode;
  readonly children: ReactNode;
}

/** One box to tick, by itself. Several that belong together are `Choices`. */
export function Box({ on, onChange, mark, children }: BoxProps) {
  return (
    <label className={styles.box}>
      <Tick box on={on} onChange={onChange} />
      <span>{children}</span>
      {mark !== undefined && <span className={styles.mark}>{mark}</span>}
    </label>
  );
}
