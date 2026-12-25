import type { ReactNode } from "react";
import styles from "./TapRow.module.css";

interface TapRowProps {
  readonly title: ReactNode;
  readonly under?: ReactNode;
  /** Where it leads out of the app, or else what its tap does. */
  readonly href?: string;
  readonly onTap?: () => void;
  /** It is there and cannot be tapped now. */
  readonly disabled?: boolean;
}

/** A row that does something at a tap, or leads away. `Row` is the one that opens in place. */
export function TapRow({ title, under, href, onTap, disabled = false }: TapRowProps) {
  const inside = (
    <>
      <span className={styles.names}>
        <span className={styles.title}>{title}</span>{" "}
        {under !== undefined && <span className={styles.under}>{under}</span>}
      </span>
      <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
        <path d="m6 3 5 5-5 5" />
      </svg>
    </>
  );
  return href === undefined ? (
    <button type="button" className={styles.row} disabled={disabled} onClick={onTap}>
      {inside}
    </button>
  ) : (
    <a className={styles.row} href={href}>
      {inside}
    </a>
  );
}
