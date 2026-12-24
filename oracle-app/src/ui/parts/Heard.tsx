import type { ReactNode } from "react";
import styles from "./Heard.module.css";

/**
 * A text for who does not see the screen: read out and not drawn. With `live` it
 * is read out as it changes, so it stands there before its words do.
 */
export function Heard({ live = false, children }: { live?: boolean; children: ReactNode }) {
  return (
    <span className={styles.heard} role={live ? "status" : undefined}>
      {children}
    </span>
  );
}
