import { Button } from "../../../sdk";
import type { Task } from "../entities/contract";
import { leftOver } from "../entities/task";
import type { Telling, TellingState } from "../use-cases/telling";
import styles from "./LeftOver.module.css";
import { WORDS } from "./words";

interface LeftOverProps {
  readonly task: Task | null;
  readonly state: TellingState;
  readonly telling: Pick<Telling, "write">;
}

/** What was typed to a way that is gone meanwhile. It is not lost without a word. */
export function LeftOver({ task, state: { typed }, telling }: LeftOverProps) {
  const left = leftOver(task, typed);
  if (left.length === 0) return null;
  return (
    <section className={styles.left} role="status">
      <p>{WORDS.changed}</p>
      <p>{WORDS.unsent}</p>
      {left.map(({ rule, way, text }) => (
        <blockquote key={`${rule} ${way}`} className={styles.text}>
          {text}
        </blockquote>
      ))}
      <Button onClick={() => left.forEach((one) => telling.write(one, ""))}>{WORDS.putAway}</Button>
    </section>
  );
}
