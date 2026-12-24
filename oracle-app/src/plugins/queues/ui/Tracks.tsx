import { type ReactNode, useMemo } from "react";
import { classes } from "../../../sdk";
import type { Stop } from "../entities/contract";
import { tracks } from "../entities/tracks";
import styles from "./Tracks.module.css";
import { WORDS } from "./words";

interface TracksProps {
  readonly stops: readonly Stop[];
  /** Whether anything stands before the split. */
  readonly comesFrom: boolean;
  /** Whether anything stands behind the join. */
  readonly goesOn: boolean;
  readonly children: (stop: Stop) => ReactNode;
}

/** Where a line splits: a track for each task under way, joined again after them (board 28 B). */
export function Tracks({ stops, comesFrom, goesOn, children }: TracksProps) {
  const { width, height, rows } = useMemo(() => tracks(stops.length), [stops.length]);
  const curves = (side: "leaves" | "joins") => (
    <svg
      className={classes(styles.curves, styles[side])}
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {rows.map((row, n) => (
        <path key={n} d={row[side]} />
      ))}
    </svg>
  );
  return (
    <div className={classes(styles.split, !comesFrom && styles.begins)}>
      {comesFrom && curves("leaves")}
      <ol className={styles.tracks} aria-label={WORDS.atOnce(stops.length)}>
        {stops.map((stop) => (
          <li key={stop.key} className={classes(styles.track, goesOn && styles.goesOn)}>
            {children(stop)}
          </li>
        ))}
      </ol>
      {goesOn && curves("joins")}
    </div>
  );
}
