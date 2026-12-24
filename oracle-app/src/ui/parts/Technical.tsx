import { WORDS } from "../words";
import styles from "./Technical.module.css";

/** Ids, commands and folders: there for who looks, and out of the way. */
export function Technical({ details }: { details: readonly { name: string; value: string }[] }) {
  if (details.length === 0) return null;
  return (
    <details className={styles.technical}>
      <summary className={styles.summary}>{WORDS.technical}</summary>
      <dl className={styles.list}>
        {details.map(({ name, value }) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd className={styles.value}>{value}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
