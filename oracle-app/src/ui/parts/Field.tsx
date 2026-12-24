"use client";

import { type ReactNode, type RefObject, useId } from "react";
import { useBusy } from "../host";
import { WORDS } from "../words";
import styles from "./Field.module.css";

/** Said once this little of the room is left. */
const NEARLY_FULL = 0.1;

interface FieldProps {
  readonly label: string;
  readonly value: string;
  readonly onChange: (value: string) => void;
  /** What helps to fill it in. */
  readonly hint?: ReactNode;
  /** More than one line high, for sentences. */
  readonly long?: boolean;
  /** The most letters it takes. */
  readonly most?: number;
  /** A phone shows its figures at once. Any letter can be typed all the same. */
  readonly figures?: boolean;
  /** The field itself, for who gives it the keyboard. */
  readonly ref?: RefObject<HTMLElement | null>;
}

/**
 * A field for the user's own words. While something is in it the app does not
 * load itself again, so nothing typed is lost to an update.
 */
export function Field({ label, value, onChange, hint, long = false, most, figures = false, ref }: FieldProps) {
  const [field, about] = [useId(), useId()];
  useBusy(value !== "");
  const left = most === undefined ? null : most - value.length;
  const full = left !== null && most !== undefined && left <= most * NEARLY_FULL;
  const shared = {
    id: field,
    className: styles.field,
    value,
    maxLength: most,
    inputMode: figures ? ("numeric" as const) : undefined,
    ref: (element: HTMLElement | null) => {
      if (ref !== undefined) ref.current = element;
    },
    "aria-describedby": about,
    onChange: (event: { target: { value: string } }) => onChange(event.target.value),
  };
  return (
    <div className={styles.whole}>
      <label htmlFor={field} className={styles.label}>
        {label}
      </label>
      {long ? <textarea rows={4} {...shared} /> : <input type="text" {...shared} />}
      <p id={about} className={styles.about}>
        {hint}
        {full && <span role="status" className={styles.left}>{WORDS.lettersLeft(left)}</span>}
      </p>
    </div>
  );
}
