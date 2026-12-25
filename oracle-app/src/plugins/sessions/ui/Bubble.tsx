import type { ReactNode } from "react";
import { classes } from "../../../sdk";
import styles from "./Bubble.module.css";

interface BubbleProps {
  readonly by: "you" | "agent";
  /** Who says it, and when, above it. */
  readonly over?: ReactNode;
  readonly children: ReactNode;
}

/** What the user said stands at the right, on a ground; the agent's at the left, on the page. */
export const Bubble = ({ by, over, children }: BubbleProps) => (
  <div className={classes(styles.said, styles[by])}>
    {over !== undefined && <p className={styles.by}>{over}</p>}
    {children}
  </div>
);

/** A text as it was typed. The device reads it in its own direction. */
export const AsTyped = ({ children }: { children: string }) => (
  <p className={styles.text} dir="auto">
    {children}
  </p>
);
