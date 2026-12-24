import { classes } from "../../../sdk";
import type { End, Stop as StopRead } from "../entities/contract";
import type { Side } from "../entities/geometry";
import { LOOKS } from "../entities/marks";
import type { Rail } from "../entities/rails";
import type { LineState } from "../use-cases/lines";
import { Mark } from "./Mark";
import type { Cells } from "./cells";
import styles from "./Stop.module.css";
import { WORDS } from "./words";

/** Where the words of a stop stand: under its mark on a line, beside it on a track, or down the page. */
export type Place = "under" | "beside" | "down";

interface Drawn {
  readonly place: Place;
  readonly rails: readonly [Rail, Rail];
  readonly cells: Cells;
}

interface StopProps extends Drawn {
  readonly stop: StopRead;
  /** Whose it is, for who hears it alone. */
  readonly name: string;
  readonly onOpen: (key: string) => void;
}

/** One stop of a line: its mark, its title, how it stands. A tap opens its sheet. */
export function Stop({ stop, name, place, rails, cells, onOpen }: StopProps) {
  const { key, kind, title, says } = stop;
  const { mark, strong, tone, current } = LOOKS[kind];
  return (
    <button
      type="button"
      className={classes(styles.stop, styles[place])}
      aria-label={`${name}: ${title}, ${says}`}
      aria-current={current ? "step" : undefined}
      aria-haspopup="dialog"
      onClick={() => onOpen(key)}
      {...cells.of(key)}
    >
      <Mark mark={mark} rails={rails} down={place === "down"} />
      <span className={styles.words}>
        <span className={classes(styles.title, strong && styles.strong)}>{title}</span>
        <span className={classes(styles.says, styles[tone])}>{says}</span>
      </span>
    </button>
  );
}

/** The key of the count at an end among a line's cells. No stop has it. */
export const endKey = (side: Side): string => `end:${side}`;

interface RestProps extends Drawn {
  readonly side: Side;
  readonly end: Pick<End, "says">;
  readonly name: string;
  readonly state: Pick<LineState, "loading" | "stuck">;
  readonly onMore: () => void;
}

/** What is not drawn at an end, counted. A tap brings more of it. */
export function StopCount({ side, end, name, state, place, rails, cells, onMore }: RestProps) {
  const says = state.loading === side ? WORDS.end.loading : state.stuck === side ? WORDS.end.stuck : WORDS.end.more;
  return (
    <button
      type="button"
      className={classes(styles.stop, styles[place])}
      aria-label={`${name}: ${end.says}, ${says}`}
      onClick={onMore}
      {...cells.of(endKey(side))}
    >
      <Mark mark="count" rails={rails} down={place === "down"} />
      <span className={styles.words}>
        <span className={styles.title}>{end.says}</span>
        <span className={classes(styles.says, state.stuck === side ? styles.bad : styles.dim)}>{says}</span>
      </span>
    </button>
  );
}
