import { ScreenLink, classes, tintOf } from "../../../sdk";
import type { Suggested as Counted } from "../entities/contract";
import styles from "./Suggestions.module.css";
import { block } from "./scrolling";

/** How much is suggested, a row for each project that has any (board 32). It opens their list. */
export function Suggested({ rows }: { rows: readonly Counted[] }) {
  if (rows.length === 0) return null;
  return (
    <ul className={styles.rows} {...block}>
      {rows.map(({ project, name, tint, says, under, opens }) => (
        <li key={project}>
          <ScreenLink screen={opens.to} query={opens.query} className={styles.row}>
            <span className={styles.names}>
              <span className={styles.count}>
                <span className={classes(styles.project, tintOf(tint))}>{name}:</span> {says}
              </span>{" "}
              <span className={styles.dim}>{under}</span>
            </span>
            <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
              <path d="m6 3 5 5-5 5" />
            </svg>
          </ScreenLink>
        </li>
      ))}
    </ul>
  );
}
