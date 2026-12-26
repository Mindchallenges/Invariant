import { Heard } from "../../../sdk";
import styles from "./Lock.module.css";

/** The lock of what asks for the passkey, and what it means for who does not see it; null where words beside it say so. */
export const Lock = ({ says }: { says: string | null }) => (
  <>
    <svg className={styles.lock} viewBox="0 0 16 16" aria-hidden="true">
      <rect x="3" y="7" width="10" height="7" rx="1.5" />
      <path d="M5.2 7V5a2.8 2.8 0 0 1 5.6 0v2" />
    </svg>
    {says !== null && <Heard>{says}</Heard>}
  </>
);
