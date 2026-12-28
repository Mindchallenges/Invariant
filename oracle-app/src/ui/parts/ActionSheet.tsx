"use client";

import { useId } from "react";
import { agoOf } from "../../entities/ago";
import type { Confirm, Job } from "../../entities/contract/actions";
import type { ActionState } from "../../use-cases/action";
import { useActionState, useActions, useHost, useNow } from "../host";
import { WORDS, wordsOfLeft, wordsOfStop } from "../words";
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
    <Sheet over={overOf(state)} title={titleOf(state)} onClose={actions.dismiss}>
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

/** Where it is done while it is asked, and after that whose it was. */
function overOf(state: Shown): string | undefined {
  if (state.step === "asked" || state.step === "sending") return state.confirm.place || undefined;
  return (state.step === "running" || state.step === "done" ? state.job?.over : null) ?? undefined;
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
      {job.why !== null && <p className={styles.why}>{job.why}</p>}
    </>
  );
}

/** What can be done now, and what is there for who wants to look closer. */
function Steps({ state }: { state: Shown }) {
  const actions = useActions();
  switch (state.step) {
    case "asked":
    case "sending":
      return <Answer confirm={state.confirm} waits={state.step === "sending"} />;
    case "done":
      return <After job={state.job} again={state.again} />;
    case "stopped":
      return isKnown(state) ? (
        <Button onClick={() => void actions.askAgain()}>{SAID.askAgain}</Button>
      ) : (
        <>
          {/* Of one the Mac has forgotten: what it did stands in its record all the same. */}
          {state.why.kind === "gone" && <Technical details={SAID.record} />}
          <Button main onClick={actions.dismiss}>
            {SAID.done}
          </Button>
        </>
      );
    default:
      return null;
  }
}

/** Half a minute, so that two minutes are not said to be one a moment later. */
const HALF = 30_000;

/** The yes, for as long as it can be given, and the way back. */
function Answer({ confirm: { run, expires, technical }, waits }: { confirm: Confirm; waits: boolean }) {
  const actions = useActions();
  const now = useNow(useHost().clock);
  const isOver = expires !== null && now >= expires * 1000;
  const left = expires === null || now === 0 ? null : wordsOfLeft(agoOf(now / 1000, expires * 1000 + HALF));
  return (
    <>
      <Technical title={SAID.exact} copies={SAID.command} details={technical} />
      <div className={styles.buttons}>
        {run === null || isOver ? (
          <Button onClick={() => void actions.askAgain()}>{SAID.askAgain}</Button>
        ) : (
          <Button main disabled={waits} onClick={() => void actions.run()}>
            {run}
          </Button>
        )}
        <Button onClick={actions.dismiss}>{SAID.goBack}</Button>
      </div>
      {run !== null && (
        <p className={styles.stands}>
          {isOver ? SAID.over : [SAID.nothingYet, ...(left === null ? [] : [SAID.stands(left)])].join(" ")}
        </p>
      )}
    </>
  );
}

/** What it all said, and once more what did not work. */
function After({ job: { ok, output }, again }: { job: Job; again: boolean }) {
  const actions = useActions();
  const about = useId();
  const canAgain = again && ok === false;
  return (
    <>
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
      <div className={styles.buttons}>
        {canAgain && (
          <Button main onClick={() => void actions.askAgain()}>
            {SAID.tryAgain}
          </Button>
        )}
        <Button main={!canAgain} onClick={actions.dismiss}>
          {SAID.done}
        </Button>
      </div>
    </>
  );
}
