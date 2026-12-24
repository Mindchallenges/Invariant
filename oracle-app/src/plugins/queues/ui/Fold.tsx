import styles from "./Fold.module.css";

interface FoldProps {
  /** What is in it, as the engine counts it. */
  readonly says: string;
  readonly open: boolean;
  readonly onToggle: () => void;
}

/** A row that opens what it counts, right below it. It keeps its place, so a second tap closes it. */
export function Fold({ says, open, onToggle }: FoldProps) {
  return (
    <button type="button" className={styles.fold} aria-expanded={open} onClick={onToggle}>
      {says}
      <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
        <path d="m3 6 5 5 5-5" />
      </svg>
    </button>
  );
}
