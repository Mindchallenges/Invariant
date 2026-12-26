import { type ReactNode, useId } from "react";
import { ScreenLink, useHasScreen } from "../../../sdk";
import type { SettingRow, SettingsGroup } from "../entities/contract";
import { Fold } from "./Fold";
import styles from "./Group.module.css";
import { Lock } from "./Lock";
import { WORDS } from "./words";

interface GroupProps {
  readonly group: SettingsGroup;
  readonly onOpen: (key: string) => void;
}

/** One group of board 5: its first rows, and the others behind one more. */
export function Group({ group: { title, more, rows }, onOpen }: GroupProps) {
  const heading = useId();
  const draw = (row: SettingRow) => (
    <li key={row.key} className={styles.row}>
      <Row row={row} onOpen={onOpen} />
    </li>
  );
  return (
    <section className={styles.group} aria-labelledby={heading}>
      <h2 id={heading} className={styles.title}>
        {title}
      </h2>
      <Fold first={rows.filter((row) => row.first).map(draw)} rest={rows.filter((row) => !row.first).map(draw)} more={more} />
    </section>
  );
}

function Row({ row, onOpen }: { row: SettingRow; onOpen: (key: string) => void }) {
  const { opens, name, value, lock } = row;
  const says = { name, value, under: row.mac ? WORDS.onThisMac : row.others, lock };
  const hasScreen = useHasScreen(opens?.to ?? "");
  if (opens?.kind === "screen" && hasScreen) {
    return (
      <ScreenLink screen={opens.to} query={opens.query} className={styles.whole}>
        <Says {...says} />
      </ScreenLink>
    );
  }
  // Also where the app was built without that screen: the row's sheet says where it is done.
  return <SheetRow {...says} onOpen={() => onOpen(row.key)} />;
}

interface SaysProps extends Pick<SettingRow, "value"> {
  readonly name: ReactNode;
  readonly under: string | null;
  readonly lock?: SettingRow["lock"];
}

/** A row that says how something stands, and opens its sheet. */
export const SheetRow = ({ onOpen, ...says }: SaysProps & { onOpen: () => void }) => (
  <button type="button" className={styles.whole} aria-haspopup="dialog" onClick={onOpen}>
    <Says {...says} />
  </button>
);

const Says = ({ name, value, under, lock = "none" }: SaysProps) => (
  <>
    <span className={styles.name}>
      {name}
      {under !== null && <span className={styles.under}>{under}</span>}
    </span>
    <span className={styles.stands}>
      {value !== null && <span className={styles.value}>{value}</span>}
      {(lock === "looser" || lock === "always") && <Lock says={WORDS.lock[lock]} />}
      <svg className={styles.leads} viewBox="0 0 16 16" aria-hidden="true">
        <path d="m6 3 5 5-5 5" />
      </svg>
    </span>
  </>
);
