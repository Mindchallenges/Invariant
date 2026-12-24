import { classes } from "../../../sdk";
import type { Mark as MarkName } from "../entities/marks";
import type { Rail } from "../entities/rails";
import styles from "./Mark.module.css";

const BEFORE: Readonly<Record<Rail, string | undefined>> = { thick: styles.thickBefore, thin: styles.thinBefore, none: undefined };
const AFTER: Readonly<Record<Rail, string | undefined>> = { thick: styles.thickAfter, thin: styles.thinAfter, none: undefined };

interface MarkProps {
  readonly mark: MarkName;
  /** The rail before and after it. */
  readonly rails: readonly [Rail, Rail];
  /** The rail goes down the page, not across it. */
  readonly down?: boolean;
}

/** A stop's mark on its piece of the rail. The words beside it say the same, so it is not read out. */
export function Mark({ mark, rails: [before, after], down = false }: MarkProps) {
  return (
    <span className={classes(styles.place, down ? styles.down : styles.across, BEFORE[before], AFTER[after])} aria-hidden="true">
      <span className={classes(styles.mark, styles[mark])}>{mark === "call" && "?"}</span>
    </span>
  );
}
