import type { ReactNode } from "react";
import styles from "./parts.module.css";

/** A piece of a screen under its own heading. */
export function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={styles.part}>
      <h3 className={styles.heading}>{title}</h3>
      {children}
    </section>
  );
}
