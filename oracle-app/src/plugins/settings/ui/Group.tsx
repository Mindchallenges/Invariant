import { useId, useState } from "react";
import { ScreenLink, TODAY, addressOf, useHasScreen } from "../../../sdk";
import type { Opens, SettingRow, SettingsGroup } from "../entities/contract";
import styles from "./Group.module.css";
import { Lock } from "./Lock";
import { WORDS } from "./words";

/** Today's page, at the screen a row names. */
const todayAt = ({ to, query }: Opens) => addressOf({ path: TODAY }, {}, { open: to, ...query });

interface GroupProps {
  readonly group: SettingsGroup;
  readonly onOpen: (key: string) => void;
}

/** One group of board 5: its first rows, and the others behind one more. */
export function Group({ group: { title, more, rows }, onOpen }: GroupProps) {
  const [all, setAll] = useState(false);
  const heading = useId();
  const shown = all ? [...rows.filter((row) => row.first), ...rows.filter((row) => !row.first)] : rows.filter((row) => row.first);
  return (
    <section className={styles.group} aria-labelledby={heading}>
      <h2 id={heading} className={styles.title}>
        {title}
      </h2>
      <ul className={styles.rows}>
        {shown.map((row) => (
          <li key={row.key} className={styles.row}>
            <Row row={row} onOpen={onOpen} />
          </li>
        ))}
        {more !== null && (
          <li className={styles.row}>
            <button type="button" className={styles.whole} aria-expanded={all} onClick={() => setAll(!all)}>
              <span className={styles.more}>{all ? WORDS.fewer : more}</span>
            </button>
          </li>
        )}
      </ul>
    </section>
  );
}

function Row({ row, onOpen }: { row: SettingRow; onOpen: (key: string) => void }) {
  const under = row.mac ? WORDS.onThisMac : row.others;
  const { opens } = row;
  const hasScreen = useHasScreen(opens?.to ?? "");
  const inside = (
    <>
      <span className={styles.name}>
        {row.name}
        {under !== null && <span className={styles.under}>{under}</span>}
      </span>
      <span className={styles.stands}>
        {row.value !== null && <span className={styles.value}>{row.value}</span>}
        {(row.lock === "looser" || row.lock === "always") && <Lock says={WORDS.lock[row.lock]} />}
        <svg className={styles.leads} viewBox="0 0 16 16" aria-hidden="true">
          <path d="m6 3 5 5-5 5" />
        </svg>
      </span>
    </>
  );
  if (opens?.kind === "screen" && hasScreen) {
    return (
      <ScreenLink screen={opens.to} query={opens.query} className={styles.whole}>
        {inside}
      </ScreenLink>
    );
  }
  if (opens?.kind === "today") {
    return (
      <a className={styles.whole} href={todayAt(opens)}>
        {inside}
      </a>
    );
  }
  // Also where the app was built without that screen: the row's sheet says where it is done.
  return (
    <button type="button" className={styles.whole} aria-haspopup="dialog" onClick={() => onOpen(row.key)}>
      {inside}
    </button>
  );
}
