import type { ReactNode } from "react";
import styles from "./Row.module.css";

interface RowProps {
  readonly title: ReactNode;
  /** The line under its name, in view while it is closed. */
  readonly under?: ReactNode;
  /** A word at its right: "Recommended". */
  readonly mark?: ReactNode;
  /** What it opens to, right below it. */
  readonly children: ReactNode;
}

/** A row that opens in place. It keeps its place, so a second tap closes it. */
export function Row({ title, under, mark, children }: RowProps) {
  return (
    <details className={styles.row}>
      <summary className={styles.summary}>
        <span className={styles.names}>
          <span className={styles.title}>{title}</span>
          {under !== undefined && <span className={styles.under}>{under}</span>}
        </span>
        {mark !== undefined && <span className={styles.mark}>{mark}</span>}
        <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
          <path d="m3 6 5 5 5-5" />
        </svg>
      </summary>
      <div className={styles.inside}>{children}</div>
    </details>
  );
}
