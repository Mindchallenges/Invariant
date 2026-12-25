import { useFocusHeld } from "../../../sdk";
import type { Task } from "../entities/contract";
import type { Telling, TellingState } from "../use-cases/telling";
import { Became } from "./Became";
import styles from "./Told.module.css";
import { WORDS, wordsOfLost } from "./words";

/** What every part of the screen needs that tells the agent something. */
export interface ToldProps {
  readonly task: Task;
  readonly telling: Telling;
  readonly state: TellingState;
}

interface BecameProps {
  readonly state: TellingState;
  readonly telling: Pick<Telling, "undo">;
}

/** What became of the choice that was sent. */
export function ToldBecame({ state: { sent, lost, undoing }, telling }: BecameProps) {
  if (sent === null) return null;
  return <Became sent={sent} lost={lost === null ? null : wordsOfLost(lost)} undoing={undoing} onUndo={() => void telling.undo()} />;
}

/** The same under the first line of the screen, where no way on it says so. */
export function ToldBefore(props: BecameProps) {
  const held = useFocusHeld();
  const { told, sent } = props.state;
  if (told === null || sent === null) return null;
  return (
    <div {...held} className={styles.before}>
      <p>{WORDS.told(told.title)}</p>
      <ToldBecame {...props} />
    </div>
  );
}
