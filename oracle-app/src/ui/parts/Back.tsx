import type { ReactNode } from "react";
import { useHasScreen } from "../host";
import styles from "./Back.module.css";
import { ScreenLink } from "./ScreenLink";

interface BackProps {
  readonly screen: string;
  /** What that screen is told, where it shows one of several. */
  readonly query?: Readonly<Record<string, string>>;
  readonly children: ReactNode;
}

/** Back to the screen this one is opened from, where the app was built with it. */
export function Back({ screen, query = {}, children }: BackProps) {
  return useHasScreen(screen) ? (
    <ScreenLink screen={screen} query={query} className={styles.back}>
      {children}
    </ScreenLink>
  ) : null;
}
