import type { ReactNode } from "react";
import styles from "./Rules.module.css";

interface ItemProps {
  readonly title: ReactNode;
  readonly under?: ReactNode;
  /** What can be done to it, at its right. */
  readonly children?: ReactNode;
}

/** A row that leads nowhere itself: it says what is so, or why nothing can be done. */
export const Item = ({ title, under, children }: ItemProps) => (
  <div className={styles.item}>
    <span className={styles.names}>
      <span className={styles.title}>{title}</span>
      {under !== undefined && (
        <>
          {" "}
          <span className={styles.dim}>{under}</span>
        </>
      )}
    </span>
    {children}
  </div>
);
