import type { ReactNode } from "react";
import styles from "./Part.module.css";

/** A piece of the screen under its own heading. */
export function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={styles.part}>
      <h3 className={styles.heading}>{title}</h3>
      {children}
    </section>
  );
}
