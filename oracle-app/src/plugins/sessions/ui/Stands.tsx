import { Ago, Part } from "../../../sdk";
import type { Step, Task } from "../entities/contract";
import { opensTalk } from "../entities/task";
import { AsTyped, Bubble } from "./Bubble";
import { Opening } from "./Doing";
import styles from "./Stands.module.css";
import { Suggested } from "./Suggested";
import { WORDS } from "./words";

export function Going({ going }: Pick<Task, "going">) {
  return going.length === 0 ? null : (
    <Part title={WORDS.going}>
      <p>{going.join(" ")}</p>
    </Part>
  );
}

/** The step that is suggested, on a ground of its own. */
export function Next({ step, isMain }: { step: Step | null; isMain: boolean }) {
  return step === null ? null : (
    <div className={styles.next}>
      <Part title={WORDS.next}>
        <Suggested step={step} isMain={isMain} />
      </Part>
    </div>
  );
}

/** What the two said last, and the way to all of it, where nothing above leads there already. */
export function Last({ task: { says, answer, step, last, conversation, closed, stopped, why_not: whyNot } }: { task: Task }) {
  const hasWay = [answer, step].some(opensTalk);
  /** Said once: the first line has it, or a way past what stops it, where its button would be. */
  const isSaid = (closed !== null && says.includes(closed)) || (stopped.length > 0 && closed === whyNot);
  return (
    <Part title={WORDS.last}>
      {last.length === 0 && <p>{WORDS.nothingSaid}</p>}
      {last.map(({ by, text, at }) => (
        <Bubble
          key={`${at} ${by}`}
          by={by}
          over={
            <>
              {WORDS.by[by]}, <Ago since={at} />
            </>
          }
        >
          <AsTyped>{text}</AsTyped>
        </Bubble>
      ))}
      {conversation === null && closed !== null && !isSaid && <p>{closed}</p>}
      {conversation !== null && !hasWay && <Opening of={conversation}>{WORDS.open}</Opening>}
    </Part>
  );
}
