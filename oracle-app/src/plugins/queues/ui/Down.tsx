"use client";

import { useMemo, useRef, useState } from "react";
import { classes, tintOf } from "../../../sdk";
import type { Side } from "../entities/geometry";
import { type Shown, atEnd, lately } from "../entities/kept";
import { downTo } from "../entities/moves";
import { railsOf } from "../entities/rails";
import type { LineState } from "../use-cases/lines";
import styles from "./Down.module.css";
import { afterGone, firstOf, keysOf, rowOf } from "./Line";
import { Stop, StopCount, endKey } from "./Stop";
import { useRoving } from "./cells";
import { block, useHeldPage } from "./scrolling";
import { WORDS } from "./words";

/** Finished stops above now when the screen opens, so that now is on the first page. */
const LATELY = 3;

interface DownProps {
  readonly state: LineState;
  readonly onMore: (side: Side) => void;
  readonly onOpen: (stop: string) => void;
}

/** The same stops down the page (board 4). Several at now stand under each other on the thick rail. */
export function Down({ state, onMore, onOpen }: DownProps) {
  const { line } = state;
  const box = useRef<HTMLOListElement>(null);
  /** Whether the reader has asked for what was before. */
  const [isWhole, setWhole] = useState(false);
  const shown = useMemo(() => (isWhole ? state.shown : withCount(state.shown)), [isWhole, state.shown]);
  const keys = useMemo(() => keysOf(shown), [shown]);
  const { onKeyDown, onFocus, onBlur, ...cells } = useRoving({
    box,
    keys,
    first: firstOf(shown),
    move: (at, key) => downTo(at, key, keys.length),
    after: afterGone(keys),
  });
  useHeldPage(box, `${isWhole} ${state.added?.number ?? 0}`);

  const all = [...shown.past, ...shown.now, ...shown.next];
  const row = rowOf(shown);
  const rail = { before: row.before, now: row.now, after: row.after };
  const count = (side: Side, at: number, onTap: () => void) => {
    const end = atEnd(shown, side);
    return (
      end !== null && (
        <li key={endKey(side)}>
          <StopCount side={side} end={end} name={line.name} state={state} place="down" rails={railsDown(at, rail)} cells={cells} onMore={onTap} />
        </li>
      )
    );
  };
  return (
    <ol
      ref={box}
      className={classes(styles.stops, tintOf(line.tint))}
      aria-label={WORDS.lineOf(line.name)}
      onKeyDown={onKeyDown}
      onFocus={onFocus}
      onBlur={onBlur}
    >
      {count("past", 0, () => (isWhole || state.shown.past.length <= LATELY ? onMore("past") : setWhole(true)))}
      {all.map((stop, n) => (
        <li key={stop.key} {...block}>
          <Stop stop={stop} name={line.name} place="down" rails={railsDown(n + (shown.earlier === null ? 0 : 1), rail)} cells={cells} onOpen={onOpen} />
        </li>
      ))}
      {count("next", keys.length - 1, () => onMore("next"))}
    </ol>
  );
}

/** Thick as far as the last one that is at now: they are under way together. */
const railsDown = (at: number, { before, now, after }: ReturnType<typeof rowOf>) =>
  railsOf(at, now > 1 ? { before: before + now - 1, now: 1, after } : { before, now, after });

/** With what is loaded and not drawn in the count above it. */
function withCount(whole: Shown): Shown {
  const { shown, hidden } = lately(whole, LATELY);
  const [first] = shown.past;
  if (hidden === 0 || first === undefined) return shown;
  const tasks = hidden + (whole.earlier?.count ?? 0);
  return { ...shown, earlier: { count: tasks, says: WORDS.earlier(tasks), at: first.key } };
}
