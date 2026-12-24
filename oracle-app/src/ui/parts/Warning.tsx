import { WORDS } from "../words";
import styles from "./Warning.module.css";

/**
 * What can go wrong, directly above the button that does it (ADR-045 I18). It
 * is told by a sign, by words and by a frame, and never by colour alone.
 *
 * Give its id to the button's `aria-describedby`, so it is heard with it.
 */
export function Warning({ id, says }: { id: string; says: string }) {
  return (
    <div id={id} className={styles.warning}>
      <svg className={styles.sign} viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3 22.5 21h-21Z" />
        <path d="M12 10v5M12 18v.01" />
      </svg>
      <p>
        <strong className={styles.careful}>{WORDS.careful}</strong> {says}
      </p>
    </div>
  );
}
