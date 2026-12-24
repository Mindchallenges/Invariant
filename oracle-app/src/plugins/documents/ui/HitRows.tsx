import { classes, tintOf } from "../../../sdk";
import type { Hit, HitRow } from "../entities/contract";
import type { Where } from "../entities/where";
import styles from "./Rows.module.css";
import { To } from "./To";

const whereIs = (project: string, { page, need, place }: Hit): Where => ({
  project,
  page,
  place: place ?? need,
  need: null,
  draft: null,
});

/** The best place's own words, with what was typed marked in them. */
function Pieces({ hit, className = styles.second }: { hit: Hit; className?: string | undefined }) {
  return (
    <span className={className}>
      {hit.heading !== "" && hit.heading !== hit.title && `${hit.heading}: `}
      {hit.pieces.map(({ text, found }, at) =>
        found ? (
          <mark key={at} className={styles.found}>
            {text}
          </mark>
        ) : (
          text
        ),
      )}
    </span>
  );
}

/** One page that was found. */
function Single({ row, hit, bare = false }: { row: HitRow; hit: Hit; bare?: boolean }) {
  return (
    <To to={whereIs(row.project, hit)} className={styles.whole}>
      {!bare && <span className={classes(styles.project, tintOf(row.tint))}>{row.name}</span>}
      <span className={styles.title}>{hit.title}</span>
      <Pieces hit={hit} />
      {!bare && <span className={styles.second}>{row.says}</span>}
    </To>
  );
}

/** A book with many: its pages open in place. */
function Several({ row, open, onOpen }: { row: HitRow; open: boolean; onOpen: (open: boolean) => void }) {
  return (
    <>
      <button type="button" className={styles.whole} aria-expanded={open} onClick={() => onOpen(!open)}>
        <span className={classes(styles.project, tintOf(row.tint))}>{row.name}</span>
        <span className={classes(styles.title, styles.apart)}>
          {row.title}
          <span className={styles.sign} aria-hidden="true">
            ›
          </span>
        </span>
        <span className={styles.second}>{row.says}</span>
      </button>
      {open && (
        <ul className={classes(styles.rows, styles.inside)}>
          {row.hits.map((hit) => (
            <li key={hit.page} className={styles.row}>
              <Single row={row} hit={hit} bare />
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

/** What was found on the page that is open: only where, since the rest is known. */
export function PlaceRows({ rows, onGo }: { rows: readonly HitRow[]; onGo: () => void }) {
  return (
    <ul className={styles.rows}>
      {rows.flatMap((row) => row.hits.map((hit) => ({ row, hit }))).map(({ row, hit }, at) => (
        <li key={at} className={styles.row}>
          <To to={whereIs(row.project, hit)} className={styles.whole} onGo={onGo}>
            <Pieces hit={hit} className={undefined} />
          </To>
        </li>
      ))}
    </ul>
  );
}

interface HitRowsProps {
  readonly rows: readonly HitRow[];
  /** The project whose hits are open. */
  readonly open: string | null;
  readonly onOpen: (project: string | null) => void;
}

/** What was found, a row each (board 10). */
export function HitRows({ rows, open, onOpen }: HitRowsProps) {
  return (
    <ul className={styles.rows}>
      {rows.map((row, at) => {
        const [first] = row.hits;
        return (
          <li key={at} className={styles.row}>
            {row.hits.length === 1 && first !== undefined ? (
              <Single row={row} hit={first} />
            ) : (
              <Several row={row} open={open === row.project} onOpen={(is) => onOpen(is ? row.project : null)} />
            )}
          </li>
        );
      })}
    </ul>
  );
}
