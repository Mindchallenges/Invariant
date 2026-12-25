import type { Mine } from "../entities/mine";
import { opensTalk } from "../entities/task";
import styles from "./Beside.module.css";
import { LeftOver } from "./LeftOver";
import { More, Recent } from "./More";
import { Next } from "./Stands";
import { Stops } from "./Stops";
import { type Shared, useTelling } from "./desk";
import { WORDS } from "./words";

interface BesideProps {
  /** The task's key. */
  readonly name: string;
  readonly shared: Shared;
  readonly onTold: (mine: Mine) => void;
}

/**
 * The task beside its conversation on a Mac. What only leads to the conversation is
 * left out, and so is what its head says already.
 */
export function Beside({ name, shared, onTold }: BesideProps) {
  const { telling, state } = useTelling(name, shared, onTold);
  const task = state.task.problem?.kind === "refused" ? null : state.task.data;
  if (task === null) return null;
  const parts = { task, telling, state };
  return (
    <section className={styles.beside} aria-label={WORDS.theTask}>
      <LeftOver {...parts} />
      <Stops {...parts} isBeside />
      <Next step={opensTalk(task.step) ? null : task.step} isMain={false} />
      <More more={task.more.filter((step) => !opensTalk(step))} />
      <Recent recent={task.recent} />
    </section>
  );
}
