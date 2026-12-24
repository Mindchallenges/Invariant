"use client";

import { type ReactNode, useId } from "react";
import { classes } from "../css";
import styles from "./Select.module.css";

interface SelectProps {
  readonly label: string;
  /** Its label stands at its left, in a row of buttons; else above it. */
  readonly beside?: boolean;
  readonly value: string;
  readonly onChange: (value: string) => void;
  /** The browser's own `option`s. */
  readonly children: ReactNode;
}

/** One of many short words, with the device's own list of them. */
export function Select({ label, beside = false, value, onChange, children }: SelectProps) {
  const field = useId();
  return (
    <div className={classes(styles.whole, beside && styles.beside)}>
      <label htmlFor={field} className={styles.label}>
        {label}
      </label>
      <select id={field} className={styles.field} value={value} onChange={(event) => onChange(event.target.value)}>
        {children}
      </select>
    </div>
  );
}
