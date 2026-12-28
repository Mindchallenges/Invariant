import type { ButtonHTMLAttributes, ReactNode } from "react";
import { classes } from "../css";
import styles from "./Button.module.css";

interface Look {
  /** The main button: one per screen or sheet. */
  readonly main?: boolean;
  readonly children: ReactNode;
}

interface Does {
  /** It sends its form, which decides what comes of it; Return in a field does the same. */
  readonly submit?: boolean;
  /** It stays pressed, as one of a few tools does. Said, and shown by more than its colour. */
  readonly pressed?: boolean;
}

const look = (main: boolean, pressed = false) =>
  classes(styles.button, main ? styles.main : styles.outlined, pressed && styles.pressed);

type Behaviour = Pick<ButtonHTMLAttributes<HTMLButtonElement>, "onClick" | "disabled" | "aria-describedby">;

export function Button({ main = false, submit = false, pressed, children, ...behaviour }: Look & Does & Behaviour) {
  return (
    <button type={submit ? "submit" : "button"} className={look(main, pressed)} aria-pressed={pressed} {...behaviour}>
      {children}
    </button>
  );
}

/**
 * A button that leaves the app, to today's page, or loads it anew. It is the browser's
 * own link: Next.js's would look for a page of the app at the address.
 */
export function LinkButton({ main = false, href, children }: Look & { readonly href: string }) {
  return (
    <a className={look(main)} href={href}>
      {children}
    </a>
  );
}
