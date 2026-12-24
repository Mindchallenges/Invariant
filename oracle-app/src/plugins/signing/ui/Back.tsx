import { ScreenLink, useHasScreen } from "../../../sdk";
import styles from "./parts.module.css";

/** Back to the screen this one is opened from, where the app was built with it. */
export function Back({ screen, children }: { screen: string; children: string }) {
  return useHasScreen(screen) ? (
    <ScreenLink screen={screen} className={styles.back}>
      {children}
    </ScreenLink>
  ) : null;
}
