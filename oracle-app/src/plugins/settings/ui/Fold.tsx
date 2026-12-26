import { type ReactNode, useState } from "react";
import styles from "./Fold.module.css";
import { WORDS } from "./words";

interface FoldProps {
  /** Items of the list, each with a key. */
  readonly first: readonly ReactNode[];
  readonly rest: readonly ReactNode[];
  /** What the row says that has the rest behind it. */
  readonly more?: string | null;
}

/** A list with its first items in view, and the rest behind one row more that opens in place. */
export function Fold({ first, rest, more = WORDS.more(rest.length) }: FoldProps) {
  const [all, setAll] = useState(false);
  return (
    <ul className={styles.list}>
      {first}
      {all && rest}
      {rest.length > 0 && more !== null && (
        <li className={styles.item}>
          <button type="button" className={styles.more} aria-expanded={all} onClick={() => setAll(!all)}>
            {all ? WORDS.fewer : more}
          </button>
        </li>
      )}
    </ul>
  );
}

/** What stands in view of a list that is not sorted for it. */
const FIRST = 3;

export const splitForFold = <T,>(items: readonly T[]): readonly [first: readonly T[], rest: readonly T[]] => [
  items.slice(0, FIRST),
  items.slice(FIRST),
];
