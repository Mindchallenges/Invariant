"use client";

import { type ReactNode, type RefObject, type UIEvent, useId, useRef } from "react";
import { piecesOf } from "../../entities/worded";
import { classes } from "../css";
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
  /** Cuts nothing that is longer, but says by how much it is: for words whose end must not be lost unseen. */
  readonly whole?: boolean;
  /** A phone shows its figures at once. Any letter can be typed all the same. */
  readonly figures?: boolean;
  /** Words of what is typed that were refused, as they were typed. Each place they still stand is marked. */
  readonly marks?: readonly string[];
  /** The field itself, for who gives it the keyboard. */
  readonly ref?: RefObject<HTMLElement | null>;
}

/**
 * A field for the user's own words. While something is in it the app does not
 * load itself again, so nothing typed is lost to an update.
 */
export function Field({ label, value, onChange, hint, long = false, most, whole = false, figures = false, marks = [], ref }: FieldProps) {
  const [field, about, named] = [useId(), useId(), useId()];
  useBusy(value !== "");
  const left = most === undefined ? null : most - value.length;
  const full = left !== null && most !== undefined && left <= most * NEARLY_FULL;
  const pieces = piecesOf(value, marks);
  const refused = marks.filter((word) => pieces.some(({ text, marked }) => marked && text === word));
  const behind = useRef<HTMLDivElement>(null);
  const shared = {
    id: field,
    className: styles.field,
    value,
    maxLength: whole ? undefined : most,
    inputMode: figures ? ("numeric" as const) : undefined,
    ref: (element: HTMLElement | null) => {
      if (ref !== undefined) ref.current = element;
    },
    "aria-describedby": refused.length > 0 ? `${about} ${named}` : about,
    "aria-invalid": refused.length > 0 || undefined,
    // The marks are drawn behind the field, so they go where its text goes.
    onScroll: ({ currentTarget }: UIEvent<HTMLElement>) => {
      behind.current?.scrollTo(currentTarget.scrollLeft, currentTarget.scrollTop);
    },
    onChange: (event: { target: { value: string } }) => onChange(event.target.value),
  };
  return (
    <div className={styles.whole}>
      <label htmlFor={field} className={styles.label}>
        {label}
      </label>
      <div className={styles.typed}>
        {refused.length > 0 && (
          <div ref={behind} aria-hidden="true" className={classes(styles.field, styles.behind, !long && styles.oneLine)}>
            {pieces.map(({ text, marked }, at) => (marked ? <mark key={at}>{text}</mark> : text))}
            {/* A field has room for a line that is still empty; a text has it only for a letter. */}
            {"\u200b"}
          </div>
        )}
        {long ? <textarea rows={4} {...shared} /> : <input type="text" {...shared} />}
      </div>
      {refused.length > 0 && (
        <p id={named} className={styles.refused}>
          {WORDS.marked(refused)}
        </p>
      )}
      <p id={about} className={styles.about}>
        {hint}
        {full && <span role="status" className={styles.left}>{left < 0 ? WORDS.lettersOver(-left) : WORDS.lettersLeft(left)}</span>}
      </p>
    </div>
  );
}
