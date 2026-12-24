import { Line } from "../../../sdk";
import type { Setting } from "../entities/contract";
import styles from "./SettingSheet.module.css";
import { WORDS } from "./words";

/** Whether it is a row that has no setting's sheet, as its key says (`SettingRow.key`). */
export const isDoor = ({ key }: Setting) => key.startsWith("door.");

/** What has no screen yet: what it is, that it is done at the Mac, and with which lines. */
export function Door({ setting: { says, value, fixed, technical } }: { setting: Setting }) {
  return (
    <>
      <p>{says}</p>
      {value !== "" && (
        <p>
          {WORDS.stands} <strong>{value}</strong>
        </p>
      )}
      <p>{fixed}</p>
      <div className={styles.step}>
        {technical.map(({ name, value: line }) => (
          <Line key={name} name={name} line={line} />
        ))}
      </div>
    </>
  );
}
