import { Button, Heard, classes, useHost, useNow } from "../../../sdk";
import type { Sent } from "../entities/contract";
import styles from "./Became.module.css";
import { WORDS } from "./words";

interface BecameProps {
  readonly sent: Sent;
  /** Why no more is known of it, or null. */
  readonly lost: string | null;
  /** It is being taken back. */
  readonly undoing: boolean;
  readonly onUndo: () => void;
}

/** What became of what was sent, and Undo for as long as the Mac allows it. */
export function Became({ sent, lost, undoing, onUndo }: BecameProps) {
  const { back } = sent;
  return (
    <>
      <p role="status" className={classes(styles.stands, styles[lost === null ? sent.tone : "warn"])}>
        {lost === null ? <Stands sent={sent} /> : lost}
      </p>
      {lost === null && back !== null && (
        <Button disabled={undoing} onClick={onUndo}>
          {back}
        </Button>
      )}
    </>
  );
}

/** Counted down for who sees it. Who listens hears it once, and not every second. */
function Stands({ sent: { says, until } }: { sent: Sent }) {
  const now = useNow(useHost().clock);
  const left = until === null || now === 0 ? 0 : Math.ceil(until - now / 1000);
  if (left <= 0) return says;
  return (
    <>
      <span aria-hidden="true">{WORDS.inSeconds(says, left)}</span>
      <Heard>{says}</Heard>
    </>
  );
}
