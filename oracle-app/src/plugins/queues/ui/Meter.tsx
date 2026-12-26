import styles from "./Meter.module.css";
import { WORDS } from "./words";

const SAID = WORDS.budget;

interface MeterProps {
  /** In percent; more than 100 fills the bar. */
  readonly used: number;
  readonly share: string;
  readonly limit: number;
  readonly stops: string;
}

const partOf = (percent: number) => `${Math.min(percent, 100)}%`;

/** Where the words at the mark begin, so that they stay within the bar's width. */
const anchorAt = (limit: number) => (limit > 70 ? "end" : limit < 30 ? "start" : "middle");

/** How much is used, as a bar with a mark at the limit: a drawing of two numbers, read out as both. */
export function Meter({ used, share, limit, stops }: MeterProps) {
  const mark = partOf(limit);
  return (
    <svg className={styles.meter} role="img" aria-label={SAID.meter(share, stops)}>
      <rect className={styles.whole} width="100%" y="14%" height="26%" rx="3" />
      <rect className={styles.used} width={partOf(used)} y="14%" height="26%" rx="3" />
      <line className={styles.mark} x1={mark} x2={mark} y1="2%" y2="52%" />
      <text className={styles.stops} x={mark} y="88%" textAnchor={anchorAt(limit)}>
        {SAID.stopsHere(stops)}
      </text>
    </svg>
  );
}
