"use client";

import { type ReactNode, useLayoutEffect, useRef } from "react";
import styles from "./Step.module.css";

interface StepProps {
  /** Which step it is. Another name is another step. */
  readonly name: string;
  readonly children: ReactNode;
}

/**
 * One step of several in the same place, on a sheet or a screen. What takes the
 * place of the step before it takes the keyboard too, so that nobody is left on a
 * button that is gone.
 */
export function Step({ name, children }: StepProps) {
  const step = useRef<HTMLDivElement>(null);
  const shown = useRef(name);
  useLayoutEffect(() => {
    if (shown.current !== name) step.current?.focus();
    shown.current = name;
  }, [name]);
  return (
    <div ref={step} tabIndex={-1} className={styles.step}>
      {children}
    </div>
  );
}
