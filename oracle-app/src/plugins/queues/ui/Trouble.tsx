"use client";

import { Age, type PollState, useHost, wordsOfProblem } from "../../../sdk";
import styles from "./Trouble.module.css";

/**
 * Why the lines are not up to date, and how old they are. The header says how old
 * the page is while all is well, so nothing stands here then.
 */
export function Trouble({ state }: { state: PollState<unknown> }) {
  const { clock } = useHost();
  if (state.problem === null) return null;
  return (
    <div className={styles.trouble}>
      <p role="status">{wordsOfProblem(state.problem, state.failures)}</p>
      <Age state={state} clock={clock} />
    </div>
  );
}
