import type { Step } from "../entities/contract";
import { Do } from "./Doing";
import styles from "./Suggested.module.css";

/** One step about the task: its name, what it does, and its button. */
export function Suggested({ step: { title, says, action }, isMain }: { step: Step; isMain: boolean }) {
  return (
    <>
      <p>
        <strong>{title}.</strong> {says}
      </p>
      <Do main={isMain} action={action} />
    </>
  );
}

/** What the first line asks for, on a ground of its own. That line is its heading. */
export function Answer(asked: { step: Step; isMain: boolean }) {
  return (
    <div className={styles.answer}>
      <Suggested {...asked} />
    </div>
  );
}
