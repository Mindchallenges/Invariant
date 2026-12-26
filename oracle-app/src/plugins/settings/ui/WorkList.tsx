import { useId } from "react";
import type { WorkChoice } from "../entities/contract";
import { Lock } from "./Lock";
import styles from "./WorkList.module.css";
import { WORDS } from "./words";

interface WorkListProps {
  readonly title: string;
  readonly choices: readonly WorkChoice[];
  readonly picked: string | null;
  readonly onPick: (value: string | null) => void;
}

/**
 * One list of a task's screen, as it was drawn and approved (ADR-045 ruling 43): a
 * panel under its name, with the ring in the middle of each row. The host's
 * `Choices` are a sheet's rows under a question, or a card each.
 */
export function WorkList({ title, choices, picked, onPick }: WorkListProps) {
  const name = useId();
  return (
    <fieldset className={styles.list}>
      <legend className={styles.title}>{title}</legend>
      <div className={styles.panel}>
        {choices.map(({ value, says, more, now, locked }) => (
          <label key={value ?? ""} className={styles.row}>
            <input
              type="radio"
              name={name}
              className={styles.ring}
              checked={value === picked}
              onChange={() => onPick(value)}
            />
            <span className={styles.words}>
              <span className={styles.says}>{says}</span> {more !== null && <span className={styles.more}>{more}</span>}
            </span>{" "}
            {now && <span className={styles.now}>{WORDS.now}</span>}
            {locked && <Lock says={WORDS.lock.choice} />}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
