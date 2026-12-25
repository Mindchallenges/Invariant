import { Ago, Part, TapRow, useActions } from "../../../sdk";
import type { Happened, Step } from "../entities/contract";
import { DoRow } from "./Doing";
import styles from "./More.module.css";
import { WORDS } from "./words";

export function More({ more }: { more: readonly Step[] }) {
  return more.length === 0 ? null : (
    <Part title={WORDS.more}>
      <ul className={styles.rows}>
        {more.map((step) => (
          <DoRow key={step.action.id} step={step} />
        ))}
      </ul>
    </Part>
  );
}

/** What happened lately. One whose result the Mac still knows opens it. */
export function Recent({ recent }: { recent: readonly Happened[] }) {
  const actions = useActions();
  return recent.length === 0 ? null : (
    <Part title={WORDS.recent}>
      <ul className={styles.rows}>
        {recent.map(({ says, at, job }) => (
          <li key={`${at} ${says}`}>
            {job === null ? (
              <p className={styles.happened}>
                <span>{says}</span> <span className={styles.when}><Ago since={at} /></span>
              </p>
            ) : (
              <TapRow title={says} under={<Ago since={at} />} onTap={() => actions.look(job)} />
            )}
          </li>
        ))}
      </ul>
    </Part>
  );
}
