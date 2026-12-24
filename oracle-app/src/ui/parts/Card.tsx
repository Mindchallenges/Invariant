import type { ReactNode } from "react";
import styles from "./Card.module.css";

/** A block of its own on the page, with what it is called and what can be done. */
export function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className={styles.card}>
      <h2 className={styles.title}>{title}</h2>
      {children}
    </section>
  );
}
