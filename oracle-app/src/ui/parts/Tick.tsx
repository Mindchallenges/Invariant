import type { InputHTMLAttributes } from "react";
import styles from "./Tick.module.css";

type Behaviour = Pick<InputHTMLAttributes<HTMLInputElement>, "name" | "aria-describedby">;

interface TickProps extends Behaviour {
  /** A box in place of a ring. */
  readonly box: boolean;
  readonly on: boolean;
  readonly onChange: (on: boolean) => void;
}

/** The browser's own ring or box, so keys and screen readers know what it is, drawn as the boards have it. */
export function Tick({ box, on, onChange, ...behaviour }: TickProps) {
  return (
    <input
      type={box ? "checkbox" : "radio"}
      className={styles.tick}
      checked={on}
      onChange={(event) => onChange(event.target.checked)}
      {...behaviour}
    />
  );
}
