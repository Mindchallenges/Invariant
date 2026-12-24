"use client";

import { useId } from "react";
import type { Confirm, Job } from "../../entities/contract/actions";
import type { ActionState } from "../../use-cases/action";
import { useActionState, useActions } from "../host";
import { WORDS, wordsOfStop } from "../words";
import styles from "./ActionSheet.module.css";
import { Button } from "./Button";
import { Sheet } from "./Sheet";
import { Technical } from "./Technical";

const SAID = WORDS.action;

/**
 * The sheet of an action, once for the whole app: what it would do, the button
 * that does it, and how it went. A screen only asks (`useActions().ask`). Its
 * words are the engine's; only the buttons that look and close are the app's.
 */
export function ActionSheet() {
  const actions = useActions();
  const state = useActionState();
  if (state.step === "none") return null;
  return (
    <Sheet title={titleOf(state)} onClose={actions.dismiss}>
      <div role="status" className={styles.said}>
        <Told state={state} />
      </div>
      <Steps state={state} />
    </Sheet>
  );
}

type Shown = Exclude<ActionState, { step: "none" }>;

/** Whether nothing was done for sure. A yes nobody answered may have been. */
const isKnown = ({ why }: Extract<ActionState, { step: "stopped" }>) =>
  why.kind !== "unsure" && why.kind !== "gone";

function titleOf(state: Shown): string {
  if (state.step === "asked" || state.step === "sending") return state.confirm.title;
  if (state.step === "running" || state.step === "done") return state.job?.headline ?? SAID.title;
  if (state.step !== "stopped") return SAID.title;
  return isKnown(state) ? SAID.notDone : SAID.notKnown;
}

/** What is read out as it changes. */
function Told({ state }: { state: Shown }) {
  switch (state.step) {
    case "asking":
      return <p>{SAID.asking}</p>;
    case "asked":
    case "sending":
      return <Question confirm={state.confirm} />;
    case "running":
      return (
        <>
          {state.job !== null && <p>{state.job.line}</p>}
          <p className={styles.dim}>{SAID.running}</p>
        </>
      );
    case "done":
      return <Outcome job={state.job} />;
    case "stopped":
      return <p>{wordsOfStop(state)}</p>;
  }
}

function Question({ confirm }: { confirm: Confirm }) {
  return (
    <>
      <p>{confirm.sentence}</p>
      {confirm.place !== "" && <p className={styles.dim}>{confirm.place}</p>}
      {confirm.ends.length > 0 && (
        <div>
          <p>{SAID.ends}</p>
          <ul className={styles.ends}>
            {confirm.ends.map((end) => (
              <li key={end}>{end}</li>
            ))}
          </ul>
        </div>
      )}
      {confirm.refused !== null && <p className={styles.bad}>{confirm.refused}</p>}
    </>
  );
}

function Outcome({ job }: { job: Job }) {
  return (
    <>
      <p>{job.line}</p>
      {job.why !== null && <p className={styles.bad}>{job.why}</p>}
    </>
  );
}

/** What can be done now, and what is there for who wants to look closer. */
function Steps({ state }: { state: Shown }) {
  const actions = useActions();
  const about = useId();
  if (state.step === "asked" || state.step === "sending") {
    const { run, technical } = state.confirm;
    return (
      <>
        {run === null ? (
          <Button onClick={() => void actions.askAgain()}>{SAID.askAgain}</Button>
        ) : (
          <Button main disabled={state.step === "sending"} onClick={() => void actions.run()}>
            {run}
          </Button>
        )}
        <Technical details={technical} />
      </>
    );
  }
  if (state.step === "done") {
    const { output } = state.job;
    return (
      <>
        <Button main onClick={actions.dismiss}>
          {SAID.done}
        </Button>
        {output !== "" && (
          <details className={styles.output}>
            <summary id={about} className={styles.summary}>
              {SAID.output}
            </summary>
            <pre className={styles.text} tabIndex={0} role="region" aria-labelledby={about}>
              {output}
            </pre>
          </details>
        )}
      </>
    );
  }
  if (state.step !== "stopped") return null;
  return isKnown(state) ? (
    <Button onClick={() => void actions.askAgain()}>{SAID.askAgain}</Button>
  ) : (
    <Button main onClick={actions.dismiss}>
      {SAID.done}
    </Button>
  );
}
