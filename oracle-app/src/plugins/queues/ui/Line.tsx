"use client";

import { memo, useCallback, useId, useMemo, useRef } from "react";
import { Heard, ScreenLink, classes, tintOf } from "../../../sdk";
import type { Line as LineRead } from "../entities/contract";
import { type Side, nearestOf } from "../entities/geometry";
import type { Shown } from "../entities/kept";
import { type Row, acrossTo } from "../entities/moves";
import { railsOf } from "../entities/rails";
import type { Held, LineState } from "../use-cases/lines";
import styles from "./Line.module.css";
import { Stop, StopCount, endKey } from "./Stop";
import { Tracks } from "./Tracks";
import { type Cells, useRoving } from "./cells";
import { block, item, useLineScroll } from "./scrolling";
import { WORDS } from "./words";

interface LineProps {
  readonly state: LineState;
  readonly held: Map<string, Held>;
  readonly onMore: (project: string, side: Side) => void;
  readonly onOpen: (stop: string) => void;
}

/** One project as a line around now (boards 1, 2 and 28 B). It is drawn again only when it has changed. */
export const Line = memo(function Line({ state, held, onMore, onOpen }: LineProps) {
  const { line, shown } = state;
  const heading = useId();
  const isEmpty = shown.past.length + shown.now.length + shown.next.length === 0;
  return (
    <section className={styles.line} aria-labelledby={heading} {...block}>
      {line.unread !== null || isEmpty ? (
        <>
          <Head line={line} heading={heading} />
          <p className={styles.instead}>{line.unread ?? WORDS.empty}</p>
        </>
      ) : (
        <Rail state={state} heading={heading} held={held} onMore={onMore} onOpen={onOpen} />
      )}
      <Added state={state} />
    </section>
  );
});

function Head({ line: { project, name, tint, says, tone, totals }, heading, toNow }: { line: LineRead; heading: string; toNow?: () => void }) {
  return (
    <div className={styles.head}>
      <div className={styles.names}>
        <h2 id={heading} className={styles.name}>
          <ScreenLink screen="project" query={{ project }} className={classes(styles.to, tintOf(tint))}>
            {name}
          </ScreenLink>
        </h2>
        <p className={classes(styles.says, styles[tone])}>{says}</p>
        {totals !== "" && <p className={styles.totals}>{totals}</p>}
      </div>
      {toNow !== undefined && (
        <button type="button" className={styles.now} aria-label={WORDS.nowOn(name)} onClick={toNow}>
          {WORDS.now}
        </button>
      )}
    </div>
  );
}

/** Says once what came in at an end, for who does not see it come. */
export function Added({ state: { added } }: { state: LineState }) {
  return <Heard live>{added !== null && <span key={added.number}>{WORDS.added[added.side](added.tasks)}</span>}</Heard>;
}

/** The keys of all cells of a line in their order. */
export const keysOf = ({ earlier, past, now, next, later }: Shown): readonly string[] => [
  ...(earlier === null ? [] : [endKey("past")]),
  ...[...past, ...now, ...next].map(({ key }) => key),
  ...(later === null ? [] : [endKey("next")]),
];

/** Where the Tab key stops first: at now, else at what comes next, else at what was last. */
export const firstOf = ({ past, now, next }: Shown): string | null => (now[0] ?? next[0] ?? past.at(-1))?.key ?? null;

export const rowOf = ({ earlier, past, now, next, later }: Shown): Row => ({
  before: past.length + (earlier === null ? 0 : 1),
  now: now.length,
  after: next.length + (later === null ? 0 : 1),
});

/**
 * The cell that takes the place of one that is gone: the nearest. A count whose
 * stops have come in leads to the first of them, seen from where its reader was.
 */
export function afterGone(keys: readonly string[]) {
  return (gone: string, before: readonly string[]): string | null => {
    const inner = gone === endKey("past") ? before[1] : gone === endKey("next") ? before.at(-2) : undefined;
    const at = inner === undefined ? -1 : keys.indexOf(inner);
    const came = at < 0 ? undefined : keys[gone === endKey("past") ? at - 1 : at + 1];
    return came ?? nearestOf(before, gone, new Set(keys));
  };
}

function Rail({ state, heading, held, onMore, onOpen }: LineProps & { readonly heading: string }) {
  const { line, shown } = state;
  const { project, name, tint } = line;
  const box = useRef<HTMLOListElement>(null);
  const keys = useMemo(() => keysOf(shown), [shown]);
  const row = useMemo(() => rowOf(shown), [shown]);
  const near = useCallback((side: Side) => onMore(project, side), [onMore, project]);
  const { onScroll, onTaken, toNow } = useLineScroll({ box, project, held, ahead: row.before, drawn: shown, onNear: near });
  const { onKeyDown, onFocus, onBlur, ...cells } = useRoving({
    box,
    keys,
    first: firstOf(shown),
    move: (at, key) => acrossTo(at, key, row),
    after: afterGone(keys),
  });
  return (
    <>
      <Head line={line} heading={heading} toNow={toNow} />
      <ol
        ref={box}
        className={classes(styles.stops, tintOf(tint), shown.now.length > 1 && styles.splits)}
        aria-label={WORDS.lineOf(name)}
        onScroll={onScroll}
        onPointerDown={onTaken}
        onWheel={onTaken}
        onKeyDown={onKeyDown}
        onFocus={onFocus}
        onBlur={onBlur}
      >
        <Items state={state} row={row} cells={cells} onMore={near} onOpen={onOpen} />
      </ol>
    </>
  );
}

interface ItemsProps {
  readonly state: LineState;
  readonly row: Row;
  readonly cells: Cells;
  readonly onMore: (side: Side) => void;
  readonly onOpen: (stop: string) => void;
}

/** The items of the list: a count, what is finished, now or the tracks, what is to come, a count. */
function Items({ state, row, cells, onMore, onOpen }: ItemsProps) {
  const { shown, line } = state;
  const { past, now, next, earlier, later } = shown;
  const splits = now.length > 1;
  // On the rail the tracks are one item, however many they are.
  const onRail: Row = { ...row, now: Math.min(now.length, 1) };
  const plain = (all: readonly LineRead["past"][number][], from: number) =>
    all.map((stop, n) => (
      <li key={stop.key} className={styles.item} data-plain="" {...item(stop.key)}>
        <Stop stop={stop} name={line.name} place="under" rails={railsOf(from + n, onRail)} cells={cells} onOpen={onOpen} />
      </li>
    ));
  const count = (side: Side, end: LineRead["earlier"], at: number) =>
    end !== null && (
      <li key={endKey(side)} className={styles.item} data-plain="">
        <StopCount side={side} end={end} name={line.name} state={state} place="under" rails={railsOf(at, onRail)} cells={cells} onMore={() => onMore(side)} />
      </li>
    );
  return (
    <>
      {count("past", earlier, 0)}
      {plain(splits ? past : [...past, ...now], earlier === null ? 0 : 1)}
      {splits && (
        <li key="now" className={styles.split} {...item("now")}>
          <Tracks stops={now} comesFrom={row.before > 0} goesOn={row.after > 0}>
            {(stop) => <Stop stop={stop} name={line.name} place="beside" rails={[row.before > 0 ? "thick" : "none", "none"]} cells={cells} onOpen={onOpen} />}
          </Tracks>
        </li>
      )}
      {plain(next, onRail.before + onRail.now)}
      {count("next", later, onRail.before + onRail.now + next.length)}
    </>
  );
}
