import type { Count } from "../entities/contract";
import { Leads } from "./Acts";
import { LeadRow, LeadRows } from "./LeadRows";
import styles from "./Screens.module.css";

interface CountsProps {
  /** In the engine's order. */
  readonly counts: readonly Count[];
  readonly onStop: (key: string) => void;
}

/** What is counted under the lines: one that has a second line is a row of its own (board 38), the others stand together. */
export function Counts({ counts, onStop }: CountsProps) {
  const rows = counts.flatMap(({ under, ...count }) => (under === null ? [] : [{ ...count, under }]));
  const others = counts.filter(({ under }) => under === null);
  return (
    <>
      {rows.length > 0 && (
        <LeadRows>
          {rows.map(({ id, says, under, opens }) => (
            <LeadRow key={id} opens={opens} title={says} under={under} onStop={onStop} />
          ))}
        </LeadRows>
      )}
      {others.length > 0 && (
        <ul className={styles.counts}>
          {others.map(({ id, says, opens }) => (
            <li key={id} className={styles.count}>
              <Leads opens={opens} onStop={onStop}>
                {says}
              </Leads>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
