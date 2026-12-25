import type { ReactNode } from "react";
import { classes } from "../../../sdk";
import styles from "./Sign.module.css";

interface SignProps {
  /** What it is called, for who does not see the sign. */
  readonly name: string;
  readonly main?: boolean;
  readonly submit?: boolean;
  readonly disabled?: boolean;
  readonly onClick?: () => void;
  /** Its sign, drawn in a square of 16. */
  readonly children: ReactNode;
}

/** A round button with a sign in place of words. */
export const Sign = ({ name, main = false, submit = false, disabled = false, onClick, children }: SignProps) => (
  <button
    type={submit ? "submit" : "button"}
    className={classes(styles.button, main ? styles.main : styles.outlined)}
    aria-label={name}
    disabled={disabled}
    onClick={onClick}
  >
    <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
      {children}
    </svg>
  </button>
);
