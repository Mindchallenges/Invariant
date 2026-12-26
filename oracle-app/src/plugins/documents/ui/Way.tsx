import type { ButtonHTMLAttributes, ReactNode } from "react";
import { ScreenLink, useHasScreen } from "../../../sdk";
import type { Opens } from "../entities/contract";
import styles from "./Way.module.css";

type WayProps = Pick<ButtonHTMLAttributes<HTMLButtonElement>, "onClick" | "onPointerDown" | "disabled" | "children">;

/** Something small that can be done where one reads: it looks like a link. */
export function Way({ children, ...does }: WayProps) {
  return (
    <button type="button" className={styles.way} {...does}>
      {children}
    </button>
  );
}

/** Where a sentence leads, for as long as this app has that screen. */
export function WayTo({ opens: { kind, to, query }, children }: { opens: Opens; children: ReactNode }) {
  const isThere = useHasScreen(to);
  if (kind !== "screen" || !isThere) return null;
  return (
    <ScreenLink screen={to} query={query} className={styles.way}>
      {children}
    </ScreenLink>
  );
}
