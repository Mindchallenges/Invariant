import { WORDS } from "../words";
import styles from "./Close.module.css";

/** The cross at the right of what lies over the page (every board with a sheet). */
export function Close({ onClose }: { onClose: () => void }) {
  return (
    <button type="button" className={styles.close} aria-label={WORDS.close} onClick={onClose}>
      <svg className={styles.cross} viewBox="0 0 18 18" aria-hidden="true">
        <path d="M3 3l12 12M15 3L3 15" />
      </svg>
    </button>
  );
}
