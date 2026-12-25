import { WORDS } from "../words";
import styles from "./Technical.module.css";

interface TechnicalProps {
  readonly details: readonly { readonly name: string; readonly value: string }[];
  /** What the row is called, where it is more than ids. */
  readonly title?: string;
}

/** Ids, commands and folders: there for who looks, and out of the way. */
export function Technical({ details, title = WORDS.technical }: TechnicalProps) {
  if (details.length === 0) return null;
  return (
    <details className={styles.technical}>
      <summary className={styles.summary}>{title}</summary>
      <dl className={styles.list}>
        {details.map(({ name, value }, at) => (
          <div key={`${at} ${name}`}>
            <dt>{name}</dt>
            <dd className={styles.value}>{value}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
