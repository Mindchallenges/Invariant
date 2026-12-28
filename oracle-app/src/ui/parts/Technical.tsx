import { WORDS } from "../words";
import { Line } from "./Line";
import styles from "./Technical.module.css";

interface TechnicalProps {
  readonly details: readonly { readonly name: string; readonly value: string }[];
  /** What the row is called, where it is more than ids. */
  readonly title?: string;
  /** The name of the detail that is a line to run, which gets a button that copies it. */
  readonly copies?: string;
}

/** Ids, commands and folders: there for who looks, and out of the way. */
export function Technical({ details, title = WORDS.technical, copies }: TechnicalProps) {
  if (details.length === 0) return null;
  return (
    <details className={styles.technical}>
      <summary className={styles.summary}>{title}</summary>
      <dl className={styles.list}>
        {details.map(({ name, value }, at) => (
          <div key={`${at} ${name}`}>
            <dt>{name}</dt>
            <dd className={styles.value}>
              {/* By its line: of another one it is not said that it was copied. */}
              {name === copies ? <Line key={value} about={name} line={value} /> : value}
            </dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
