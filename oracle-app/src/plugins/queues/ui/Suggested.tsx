import { classes, tintOf } from "../../../sdk";
import type { Suggested as Counted } from "../entities/contract";
import { LeadRow, LeadRows } from "./LeadRows";
import styles from "./Suggestions.module.css";

/** How much is suggested, a row for each project that has any (board 32). It opens their list. */
export function Suggested({ rows, onStop }: { rows: readonly Counted[]; onStop: (key: string) => void }) {
  if (rows.length === 0) return null;
  return (
    <LeadRows>
      {rows.map(({ project, name, tint, says, under, opens }) => {
        const title = (
          <>
            <span className={classes(styles.project, tintOf(tint))}>{name}:</span> {says}
          </>
        );
        return <LeadRow key={project} opens={opens} title={title} under={under} onStop={onStop} />;
      })}
    </LeadRows>
  );
}
